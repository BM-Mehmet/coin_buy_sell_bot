import time
from input_params import *
from output_params import data
from indikator import indicator
from data import *
from mail import *

previous_signals = {}

while True:
    for entry in data:
        symbol = entry["params"]
        period = entry["period"]
        leverage_amount = entry["leverage_amount"]
        entry_price = entry["entry_price"]

        result = indicator(symbol, period)

        # Son sinyali al
        last_signal_type = result['last_signal_type']
        last_price = result['last_price']
        last_signal_time = result['last_signal_time']

        if last_signal_type and last_signal_time:
            # Eğer sinyal türü ve zamanı mevcutsa
            if symbol not in previous_signals or previous_signals[symbol] != last_signal_time:
                # Eğer daha önce sinyalin zamanı kaydedilmemişse veya değişmişse
                print(f"Yeni sinyal tespit edildi: {last_signal_time} - {symbol}")

                response = marjin_type(symbol)
                time.sleep(1)
                response2 = leverage(symbol, leverage_amount)
                time.sleep(1)
                response3 = position(symbol)
                time.sleep(1)
                response4 = order(symbol, last_signal_type, last_price, entry_price)
                send_mail(symbol, last_signal_type, entry_price, last_price, last_signal_time)

                pnl = response3["unRealizedProfit"]
                lik = response3["liquidationPrice"]
                print(response)
                print(response2)
                print(response3)
                print(response4)
                print("PNL: ", pnl[0])
                print("LIK: ", lik[0])

                if "stop_loss_order_id" in response4 and "take_profit_order_id" in response4:
                    monitor_orders(symbol, response4["stop_loss_order_id"], response4["take_profit_order_id"])
                else:
                    print(response4)

                # E-posta gönder

                # Güncellenmiş sinyal zamanını kaydet
                previous_signals[symbol] = last_signal_time
            else:
                print ("Yeni sinyal bekleniyor.")          
    time.sleep(5)
