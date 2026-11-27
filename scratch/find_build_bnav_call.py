with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

for i, l in enumerate(text.splitlines()):
    if 'buildBottomNav(' in l:
        print(f"Line {i+1}: {l.strip()}")
