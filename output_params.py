# Dosyadan verileri okuyup değişkenlere atama
with open('veriler.txt', 'r') as file:
    lines = file.readlines()

# Verileri işleyip değişkenlere atama
data = []
for i in range(0, len(lines), 5):  # Her veri seti 5 satır sürdüğü için
    params_line = lines[i].strip()
    leverage_amount_line = lines[i+1].strip()
    period_line = lines[i+2].strip()
    entry_price_line = lines[i+3].strip()
    
    # Satırlardan değerleri ayıkla
    params = params_line.split(": ")[1]
    leverage_amount = float(leverage_amount_line.split(": ")[1])
    period = period_line.split(": ")[1]
    entry_price = float(entry_price_line.split(": ")[1])
    
    data.append({
        "params": params,
        "leverage_amount": leverage_amount,
        "period": period,
        "entry_price": entry_price
    })