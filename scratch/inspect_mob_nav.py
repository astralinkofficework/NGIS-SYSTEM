with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'MOB_NAV_TABS' in l or 'buildBottomNav' in l:
        print(f"Line {i+1}: {l.strip()}")
        for j in range(i, min(len(lines), i+35)):
            print(f"  {lines[j].rstrip()}")
        print('---')
