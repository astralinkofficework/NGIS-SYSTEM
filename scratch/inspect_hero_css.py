with open('assets/css/hero.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines in hero.css: {len(lines)}")
for i, l in enumerate(lines[:60]):
    print(f"{i+1}: {l.rstrip()}")
