with open('assets/css/app.css', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '.mob-bottomnav' in l or 'mob-bn-item' in l:
        print(f"Line {i+1}: {l.strip()}")
        for j in range(i, min(len(lines), i+20)):
            print(f"  {lines[j].rstrip()}")
        print('---')
