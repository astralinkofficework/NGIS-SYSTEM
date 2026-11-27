with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[220:340]):
    print(f"{i+221}: {l.rstrip()}")
