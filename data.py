import json
from urllib.parse import urlencode, urljoin
from key import *
import time
import pandas as pd
import requests as r
import hmac
import hashlib

BASE_URL = "https://fapi.binance.com/"

def get_server_time():
    try:
        response = r.get(urljoin(BASE_URL, "fapi/v1/time"))
        response.raise_for_status()  # Hata durumunda bir istisna fırlatır
        return response.json()["serverTime"]
    except r.exceptions.RequestException as e:
        print(f"Failed to get server time: {e}")
        return None

def timestamp():
    server_time = get_server_time()
    if server_time:
        return server_time
    else:
        return int(time.time() * 1000)  # Sunucu zamanını alamazsanız yerel zamanı kullanın

def create_signature(params):
    query_string = urlencode(params)
    return hmac.new(secretKey.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256).hexdigest()

def send_request(method, endpoint, params):
    url = urljoin(BASE_URL, endpoint)
    headers = {
        "Content-Type": "application/json",
        "X-MBX-APIKEY": apikey
    }
    params["signature"] = create_signature(params)
    response = r.request(method, url, headers=headers, params=params)
    try:
        return response.json()
    except json.JSONDecodeError:
        print("Response:", response.text)
        return None

def marjin_type(symbol_name):
    params = {
        "symbol": symbol_name, "marginType": "ISOLATED", "timestamp": timestamp()
    }
    response = send_request("POST", "fapi/v1/marginType", params)
    return response

def leverage(symbol_name, leverage):
    params = {
        "symbol": symbol_name, "leverage": leverage, "timestamp": timestamp()
    }
    response = send_request("POST", "fapi/v1/leverage", params)
    return response

def order(symbol_name, buy_sel, price, quantity):

    quantity = quantity / price
    quantity = round(quantity, 0)
    side = buy_sel.upper()
    params = {
        "symbol": symbol_name,
        "side": side,
        "type": "LIMIT",
        "price": price,
        "quantity": quantity,
        "timeInForce": "GTC",
        "timestamp": timestamp()
    }

    response = send_request("POST", "fapi/v1/order", params)

    if response and response.get("status") in ["NEW", "PARTIALLY_FILLED"]:
        stop_loss_price = round(float(price) * 0.9, 2) if side == "BUY" else round(float(price) * 1.1, 2)
        take_profit_price = round(float(price) * 1.1, 2) if side == "BUY" else round(float(price) * 0.9, 2)
        
        # Stop-loss emri
        stop_loss_params = {
            "symbol": symbol_name,
            "side": "SELL" if side == "BUY" else "BUY",
            "type": "STOP_MARKET",
            "stopPrice": stop_loss_price,
            "quantity": quantity,
            "timestamp": timestamp()
        }
        stop_loss_response = send_request("POST", "fapi/v1/order", stop_loss_params)
        
        # Take-profit emri
        take_profit_params = {
            "symbol": symbol_name,
            "side": "SELL" if side == "BUY" else "BUY",
            "type": "TAKE_PROFIT_MARKET",
            "stopPrice": take_profit_price,
            "quantity": quantity,
            "timestamp": timestamp()
        }
        take_profit_response = send_request("POST", "fapi/v1/order", take_profit_params)

        if stop_loss_response and take_profit_response:
            stop_loss_order_id = stop_loss_response.get("orderId")
            take_profit_order_id = take_profit_response.get("orderId")
            return {
                "order": response,
                "stop_loss": stop_loss_response,
                "take_profit": take_profit_response,
                "stop_loss_order_id": stop_loss_order_id,
                "take_profit_order_id": take_profit_order_id
            }
        else:
            return {"order": response, "message": "Failed to create stop-loss or take-profit orders"}
    else:
        return {"order": response, "message": "Order not filled, cannot set stop-loss and take-profit"}

def position(symbol_name):
    params = {
        "symbol": symbol_name, "timestamp": timestamp()
    }
    response = send_request("GET", "fapi/v2/positionRisk", params)
    
    if response:
        # Yanıtın uygun formatta olduğunu doğrulayın
        if isinstance(response, list):
            data = pd.DataFrame(response)
            return data
        else:
            print("Response is not a list. Response:", response)
            return pd.DataFrame()  # Boş bir veri çerçevesi döndür
    else:
        print("No response received.")
        return pd.DataFrame()  # Boş bir veri çerçevesi döndür


def cancel_order(symbol_name, order_id):
    params = {
        "symbol": symbol_name,
        "orderId": order_id,
        "timestamp": timestamp()
    }
    return send_request("DELETE", "fapi/v1/order", params)

def monitor_orders(symbol_name, stop_loss_order_id, take_profit_order_id):
    while True:
        time.sleep(1)
        params = {
            "symbol": symbol_name,
            "timestamp": timestamp()
        }
        response = send_request("GET", "fapi/v1/openOrders", params)
        if response:
            open_orders = {order["orderId"] for order in response}
            if stop_loss_order_id not in open_orders:
                cancel_order(symbol_name, take_profit_order_id)
                print("Stop-loss order filled. Take-profit order cancelled.")
                break
            if take_profit_order_id not in open_orders:
                cancel_order(symbol_name, stop_loss_order_id)
                print("Take-profit order filled. Stop-loss order cancelled.")
                break


