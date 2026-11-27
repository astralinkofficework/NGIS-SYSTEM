with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

for i, l in enumerate(text.splitlines()):
    if 'bottomNav' in l or 'bottomnav' in l or 'mobBottomNav' in l:
        print(f"Line {i+1}: {l.strip()}")
