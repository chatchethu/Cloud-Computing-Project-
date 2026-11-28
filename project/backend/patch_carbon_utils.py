import os

calc_path = os.path.join(os.path.dirname(__file__), "app", "carbon", "calculator.py")
with open(calc_path, "r", encoding="utf-8") as f:
    text = f.read()

target = '"ap-south-1":     708.0,   # Mumbai (India coal-heavy grid)'
replacement = '"ap-south-1":     708.0,   # Mumbai (India coal-heavy grid)\n    "ap-south-2":     708.0,   # Hyderabad (India CEA baseline v19)'
if "ap-south-2" not in text:
    text = text.replace(target, replacement)
    with open(calc_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("calculator.py patched")
else:
    print("calculator.py already has ap-south-2")

client_path = os.path.join(os.path.dirname(__file__), "app", "carbon", "client.py")
with open(client_path, "r", encoding="utf-8") as f:
    c_text = f.read()

c_target = '"ap-south-1":     "IN-WE",'
c_rep = '"ap-south-1":     "IN-WE",\n    "ap-south-2":     "IN-SO",'
if "ap-south-2" not in c_text:
    c_text = c_text.replace(c_target, c_rep)
    with open(client_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(c_text)
    print("client.py patched")
else:
    print("client.py already has ap-south-2")
