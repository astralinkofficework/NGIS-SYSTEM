with open('assets/css/app.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(3465, 3510):
    print(f"{i+1}: {lines[i].rstrip()}")
