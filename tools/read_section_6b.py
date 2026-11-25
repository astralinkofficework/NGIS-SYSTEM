with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '6b. Hero Surface Contrast Adaptation' in line:
        print(''.join(lines[i:i+120]))
        break
