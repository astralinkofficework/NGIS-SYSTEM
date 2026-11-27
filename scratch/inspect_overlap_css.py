with open('assets/css/overlap.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines in overlap.css: {len(lines)}")
for i, l in enumerate(lines[:50]):
    print(f"{i+1}: {l.rstrip()}")
