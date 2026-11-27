with open('pages/teacher/teacher.html', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '<main' in l or 'id="heroBanner"' in l or 'HERO_CONFIG' in l:
        print(f'{i+1}: {l.rstrip()}')
        for j in range(i, min(len(lines), i+15)):
            print(f"  {lines[j].rstrip()}")
        print('---')
