with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[340:440]):
    print(f"{i+341}: {l.rstrip()}")
