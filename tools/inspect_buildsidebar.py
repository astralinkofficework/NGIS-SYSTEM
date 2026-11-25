with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'buildSidebar' in line:
        print(f'Line {i+1}: {line}')
        print(''.join(lines[i:i+40]))
        break
