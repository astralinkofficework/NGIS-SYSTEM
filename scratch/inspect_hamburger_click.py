with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[3785:3830]):
    print(f"{i+3786}: {l.rstrip()}")
