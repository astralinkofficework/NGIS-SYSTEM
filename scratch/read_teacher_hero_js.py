with open('pages/teacher/js/hero.js', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

print(f"Total lines: {len(lines)}")
for i, l in enumerate(lines[:100]):
    print(f'{i+1}: {l.rstrip()}')
