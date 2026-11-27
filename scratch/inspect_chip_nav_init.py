with open('assets/js/chip-nav.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'init:' in l or 'function init' in l or 'init()' in l:
        print(f"Line {i+1}: {l.strip()}")
        for j in range(i, min(len(lines), i+40)):
            print(f"  {lines[j].rstrip()}")
        print('---')
