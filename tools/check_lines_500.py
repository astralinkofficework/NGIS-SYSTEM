with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(500, min(len(lines), 570)):
    print(f'{i+1}: {lines[i].strip()}')
