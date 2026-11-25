with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'Hero Surface Contrast Adaptation' in line:
        print(''.join(lines[i:i+70]))
        break
