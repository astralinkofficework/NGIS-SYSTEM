with open(r'assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'backdrop-filter' in l:
        print(f"Line {i+1}: {l.strip()}")
        # print context around it
        start = max(0, i-15)
        end = min(len(lines), i+15)
        for j in range(start, end):
            print(f"  {j+1}: {lines[j].strip()}")
        print("="*60)
