with open('assets/css/hero.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(160, 260):
    print(f"{i+1}: {lines[i].rstrip()}")
