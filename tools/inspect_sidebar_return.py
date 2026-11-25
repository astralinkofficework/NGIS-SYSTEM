with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines[1125:1300], 1126):
    if 'return el(' in line or '<aside' in line or '<nav' in line:
        print(f'Line {i}:')
        print(''.join(lines[i-1:i+40]))
        break
