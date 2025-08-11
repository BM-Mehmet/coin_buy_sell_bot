import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
import ssl
from gkey import *

def send_mail(symbol, last_signal_type, entry_price, last_price, last_signal_time):
    # E-posta içeriği
    subject = f"{symbol} İçin Yeni İşlem Sinyali"
    body = (
        f"Yeni işleme girildi!\n"
        f"Girilen Coin: {symbol}\n"
        f"Sinyal türü: {last_signal_type}\n"
        f"Sinyal fiyatı: {last_price:.4f}\n"
        f"Açılan işlem fiyatı: {entry_price}$\n"
        f"Girilen tarih: {last_signal_time}"
    )

    # Mesaj oluştur
    message = MIMEMultipart()
    message['From'] = EMAIL
    message['Subject'] = subject

    # E-posta gövdesini ekle
    message.attach(MIMEText(body, 'plain'))

    # Resmi oku ve ekle
    image_filename = f"{symbol}.png"
    try:
        with open(image_filename, "rb") as image_file:
            img = MIMEImage(image_file.read(), name=image_filename)
            message.attach(img)
    except FileNotFoundError:
        print(f"Grafik dosyası bulunamadı: {image_filename}")

    # Bağlantıyı oluştur ve e-posta gönder
    context = ssl.create_default_context()
    try:
        with smtplib.SMTP(SMTP_SERVER, PORT) as server:
            server.ehlo()  # Greet the server
            server.starttls(context=context)  # Secure the connection
            server.ehlo()  # Greet the server again
            server.login(EMAIL, PASSWORD)
            server.sendmail(EMAIL, "recievermail@example.com", message.as_string())
            print(f"{symbol} için mail gönderildi!")
    except Exception as e:
        print(f"Error: {e}")

