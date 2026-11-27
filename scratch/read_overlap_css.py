with open('pages/student/css/overlap.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines: {len(lines)}")
for i, l in enumerate(lines[:60]):
    print(f"{i+1}: {l.rstrip()}")
