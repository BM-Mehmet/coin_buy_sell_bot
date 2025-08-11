import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import talib as ta
import requests as r
from urllib.parse import urljoin
from output_params import params,period
# Temel URL'yi tanımlayın
BASE_URL = "https://api.binance.com/api/v3/"

# Veriyi çekme fonksiyonu
def get_data_symbols(symbol_name, period, limit):
    params = {
        "symbol": symbol_name,
        "interval": period,
        "limit": limit,
    }
    url = urljoin(BASE_URL, "klines")
    response = r.get(url, params=params).json()
    converted = pd.DataFrame(response, columns=[
        "Kline open time", "Open price", "High price", "Low price",
        "Close price", "Volume", "Kline Close time", "Quote asset volume",
        "Number of trades", "Taker buy base asset volume",
        "Taker buy quote asset volume", "Unused field, ignore"
    ])
    converted["Kline open time"] = pd.to_datetime(converted["Kline open time"], unit='ms')
    converted.set_index("Kline open time", inplace=True)
    converted.rename(columns={
        "Open price": "open",
        "High price": "high",
        "Low price": "low",
        "Close price": "close",
        "Volume": "volume"
    }, inplace=True)
    converted = converted.astype(float)
    return converted

# RSI ve MACD hesaplama fonksiyonları
def calculate_indicators(df, rsi_length=14, slow_ema=26, fast_ema=12, signal_ema=9):
    df['RSI'] = ta.RSI(df['close'], timeperiod=rsi_length)
    
    # MACD hesaplama
    ema_slow = df['close'].ewm(span=slow_ema, min_periods=slow_ema - 1, adjust=False).mean()
    ema_fast = df['close'].ewm(span=fast_ema, min_periods=fast_ema - 1, adjust=False).mean()
    df['MACD'] = ema_fast - ema_slow
    df['Signal Line'] = df['MACD'].ewm(span=signal_ema, min_periods=signal_ema - 1, adjust=False).mean()
    
    # Sinyalleri hesaplama
    df['Signal'] = np.nan
    df['Signal'] = df['Signal'].astype('object')  # Signal sütununu object türüne dönüştür

    df.loc[df['RSI'] > 58, 'Signal'] = 'Sell'  # RSI 60 üzerinde "Sell" sinyali
    df.loc[df['RSI'] < 30, 'Signal'] = 'Buy'   # RSI 30 altında "Buy" sinyali
    
    current_signal = None
    for i in range(len(df)):
        if pd.notna(df['Signal'].iloc[i]):
            current_signal = df['Signal'].iloc[i]
        df.loc[df.index[i], 'Signal'] = current_signal

    # İlgili fiyat hareketlerine göre sinyalleri güncelle
    for i in range(len(df) - 1):
        if df['Signal'].iloc[i] == 'Buy' and df['close'].iloc[i + 1] < df['close'].iloc[i]:
            df.loc[df.index[i], 'Signal'] = np.nan
        elif df['Signal'].iloc[i] == 'Sell' and df['close'].iloc[i + 1] > df['close'].iloc[i]:
            df.loc[df.index[i], 'Signal'] = np.nan
    
    df.loc[(df['RSI'] >= 30) & (df['RSI'] <= 58), 'Signal'] = np.nan
    
    return df


def plot_indicators(df, title_prefix=''):
    plt.figure(figsize=(14, 14))

    # Kapanış fiyatı, açılış fiyatı ve sinyaller grafiği
    plt.subplot(4, 1, 1)
    plt.plot(df.index, df['close'], label='Close Price', color='blue')
    plt.plot(df.index, df['open'], label='Open Price', color='orange', linestyle='--')
    buy_signals = df[df['Signal'] == 'Buy']
    sell_signals = df[df['Signal'] == 'Sell']
    plt.scatter(buy_signals.index, buy_signals['close'], marker='^', color='green', label='Buy Signal', alpha=1)
    plt.scatter(sell_signals.index, sell_signals['close'], marker='v', color='red', label='Sell Signal', alpha=1)
    
    # Emirlerin fiyat ve zaman bilgilerini ekleme
    for i, row in buy_signals.iterrows():
        plt.text(i, row['close'], f'Buy: {row["close"]:.2f}\n{row.name.strftime("%Y-%m-%d %H:%M")}', fontsize=9, color='black', ha='center')
    for i, row in sell_signals.iterrows():
        plt.text(i, row['close'], f'Sell: {row["close"]:.2f}\n{row.name.strftime("%Y-%m-%d %H:%M")}', fontsize=9, color='black', ha='center')

    # Açılış ve kapanış fiyatlarını metin olarak ekleme
    for i, row in df.iterrows():
        plt.text(i, row['open'], f'{row["open"]:.2f}', fontsize=8, color='orange', ha='center', va='bottom')
        plt.text(i, row['close'], f'{row["close"]:.2f}', fontsize=8, color='blue', ha='center', va='bottom')
        
    plt.title(f'{title_prefix} Fiyat ve AL SAT Sinyalleri')
    plt.xlabel('Tarih')
    plt.ylabel('Fiyat')
    plt.legend()

    # RSI grafiği
    plt.subplot(4, 1, 2)
    plt.plot(df.index, df['RSI'], label='RSI', color='blue')
    plt.axhline(y=70, color='red', linestyle='--', label='Overbought')
    plt.axhline(y=60, color='black', linestyle='--', label='Overcenter')
    plt.axhline(y=30, color='green', linestyle='--', label='Oversold')
    plt.axhline(y=20, color='cyan', linestyle='--', label='Overend')
    plt.scatter(buy_signals.index, buy_signals['RSI'], marker='^', color='green', label='Buy Signal', alpha=1)
    plt.scatter(sell_signals.index, sell_signals['RSI'], marker='v', color='red', label='Sell Signal', alpha=1)

    # MACD grafiği
    plt.subplot(4, 1, 3)
    plt.plot(df.index, df['MACD'], label='MACD', color='blue')
    plt.plot(df.index, df['Signal Line'], label='Signal Line', color='red', linestyle='--')
    plt.axhline(y=0, color='black', linestyle='--', label='Overcenter')
    plt.fill_between(df.index, df['MACD'], df['Signal Line'], where=df['MACD'] >= df['Signal Line'], facecolor='green', alpha=0.5, label='Boğa Piyasası')
    plt.fill_between(df.index, df['MACD'], df['Signal Line'], where=df['MACD'] < df['Signal Line'], facecolor='red', alpha=0.5, label='Ayı Piyasası')

    plt.title(f'{title_prefix} MACD ve Sinyal Hattı')
    plt.xlabel('Tarih')
    plt.ylabel('MACD')
    plt.legend()

    plt.tight_layout()
    plt.savefig(f'{title_prefix}.png')  # Grafiği dosya olarak kaydet
    plt.close()

# MACD sinyalleri arasındaki geçişleri kontrol eden fonksiyon
def execute_orders(df):
    df['Order'] = np.nan
    df['Order'] = df['Order'].astype('object')  # Order sütununu object türüne dönüştür
    df['Order Price'] = np.nan

    position = None

    for i in range(1, len(df)):
        # Önceki pozisyonu koruyup geçerli sinyali belirle
        if df['Signal'].iloc[i] == 'Buy' and position != 'Buy':
            df.loc[df.index[i], 'Order'] = 'Buy'
            df.loc[df.index[i], 'Order Price'] = df['close'].iloc[i]
            position = 'Buy'
        elif df['Signal'].iloc[i] == 'Sell' and position != 'Sell':
            df.loc[df.index[i], 'Order'] = 'Sell'
            df.loc[df.index[i], 'Order Price'] = df['close'].iloc[i]
            position = 'Sell'

    return df
def indicator(symbol, period):
    limit = 1000

    # Veriyi çekme ve işleme
    df = get_data_symbols(symbol, period, limit)
    df = calculate_indicators(df)
    df = execute_orders(df)

    # Son 30 veriyi çek
    df_last = df.tail(30)
    plot_indicators(df_last, title_prefix=symbol)

    # Son 'Buy' veya 'Sell' sinyalini alma
    signal_df = df[df['Signal'].notna()]

    if not signal_df.empty:
        last_signal = signal_df.iloc[-1]
        last_price = last_signal['close']
        last_signal_type = last_signal['Signal']
        last_signal_time = last_signal.name
    else:
        last_signal_type = None
        last_price = None
        last_signal_time = None

    last_signal_type = str(last_signal_type)
    last_price = float(last_price) if last_price is not None else None
    last_signal_time = last_signal_time.strftime('%Y-%m-%d %H:%M:%S') if last_signal_time else None


    # Sonuçları yazdırma
    # print(df_last[['close', 'RSI', 'MACD', 'Signal Line', 'Signal', 'Order', 'Order Price']])
    print(f"Son Sinyal: {last_signal_type}")
    print(f"Son Fiyat: {last_price:.4f}" if last_price is not None else "Son fiyat bulunamadı")
    print(f"Son Sinyal Zamanı: {last_signal_time}")
    return {
        "symbol": symbol,
        "last_signal_type": last_signal_type,
        "last_price": last_price,
        "last_signal_time": last_signal_time
    }
