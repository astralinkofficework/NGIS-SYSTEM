with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'toggleNav' in l:
        print(f"{i+1}: {l.rstrip()}")
