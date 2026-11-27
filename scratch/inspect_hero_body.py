with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[440:530]):
    print(f"{i+441}: {l.rstrip()}")
