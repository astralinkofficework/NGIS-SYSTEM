with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'class="brand"' in line or 'sidebar-brand' in line or 'sidebar-header' in line:
        print(f'Line {i+1}: {line}')
        print(''.join(lines[max(0, i-5):min(len(lines), i+30)]))
        break
