with open('pages/teacher/js/hero.js', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

for i in range(100, 140):
    print(f'{i+1}: {lines[i].rstrip()}')
