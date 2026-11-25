with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '176B45' in line:
        print(f'{i+1}: {line.strip()}')
