import requests
import time
import hmac
import hashlib
from urllib.parse import urlencode, urljoin
from key import apikey, secretKey

BASE_URL = "https://fapi.binance.com/"

def get_server_time():
    try:
        response = requests.get(urljoin(BASE_URL, "fapi/v1/time"))
        response.raise_for_status()
        return response.json()["serverTime"]
    except requests.exceptions.RequestException as e:
        print(f"Failed to get server time: {e}")
        return None

def get_timestamp():
    server_time = get_server_time()
    if server_time:
        return server_time
    else:
        return int(time.time() * 1000)

def create_signature(params, secret_key):
    query_string = urlencode(params)
    return hmac.new(secret_key.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256).hexdigest()

def get_futures_balance(api_key, secret_key):
    url = urljoin(BASE_URL, 'fapi/v2/balance')
    timestamp = get_timestamp()
    params = {
        'timestamp': timestamp
    }
    signature = create_signature(params, secret_key)
    params['signature'] = signature

    headers = {
        'X-MBX-APIKEY': api_key
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"HTTP Hatası: {e}")
        return None

def has_sufficient_balance(symbol, amount, api_key, secret_key):
    balance_data = get_futures_balance(api_key, secret_key)
    if balance_data:
        for asset in balance_data:
            if asset['asset'] == symbol:
                free_balance = float(asset['balance'])
                return free_balance >= amount
    return False

def is_futures_pair_exists(symbol):
    try:
        url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
        response = requests.get(url)
        data = response.json()
        symbols = [pair['symbol'] for pair in data['symbols']]
        return symbol in symbols
    except Exception as e:
        print(f"Hata: {e}")
        return False

def get_balance(api_key, secret_key):
    balance_data = get_futures_balance(api_key, secret_key)
    if balance_data:
        for asset in balance_data:
            if asset['asset'] == 'USDT':
                return float(asset['balance'])
    return 0.0

# Ana kod akışı
balance = get_balance(apikey, secretKey)
print("Hesabınızda kullanılabilir", balance, "$ bakiye bulunuyor.")

if balance <= 0:
    print("Hesabınızda yeterli bakiye bulunmuyor. Program sonlandırılıyor.")
else:
    count = int(input("İşlem açmak istediğiniz coin adedini giriniz: "))

    with open('veriler.txt', 'w') as file:
        for i in range(count):
            if balance <= 0:
                print("Bakiye bitti. Yeni işlem yapılamıyor.")
                break
            
            while True:
                params = input("İşlem çiftini yazınız ör BTCUSDT: ").upper()
                if is_futures_pair_exists(params):
                    break
                print(f"{params} vadeli işlem pazarında bulunmuyor. Lütfen geçerli bir işlem çifti girin.")
            
            while True:
                try:
                    leverage_amount = int(input("Kaldıraç miktarını girin: "))
                    if leverage_amount > 0:
                        break
                    print("Kaldıraç miktarı pozitif bir sayı olmalıdır.")
                except ValueError:
                    print("Geçersiz kaldıraç miktarı. Lütfen bir tamsayı girin.")
            
            while True:
                period = input("Zaman periyodunu girin ör 1h veya 15m: ").lower()
                if period in ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d', '3d', '1w', '1M']:
                    break
                print("Geçersiz zaman periyodu. Lütfen tekrar deneyin.")
            
            while True:
                try:
                    entry_price = float(input("İşlem açmak istediğiniz parayı girin: "))
                    symbol = params[:-4]  # Örneğin BTCUSDT'den BTC'yi almak için
                    amount_needed = entry_price / leverage_amount
                    if balance >= amount_needed:
                        balance -= amount_needed
                        break
                    print("Cüzdanda yeterli bakiye bulunmuyor.")
                except ValueError:
                    print("Geçersiz giriş fiyatı. Lütfen bir sayı girin.")
            
            # Dosyaya yaz
            file.write(f"İşlem Çifti: {params}\n")
            file.write(f"Kaldıraç Miktarı: {leverage_amount}\n")
            file.write(f"Zaman Periyodu: {period}\n")
            file.write(f"Giriş Fiyatı: {entry_price}\n")
            file.write("\n")  # Her işlem arasında boş bir satır bırak
