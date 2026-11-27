with open('pages/student/css/overlap.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '@media' in l:
        print(f"Line {i+1}: {l.strip()}")
        for j in range(i, min(len(lines), i+15)):
            print(f"  {lines[j].rstrip()}")
        print('---')
