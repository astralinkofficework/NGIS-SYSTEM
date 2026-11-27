with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[3320:3370]):
    print(f"{i+3321}: {l.rstrip()}")
