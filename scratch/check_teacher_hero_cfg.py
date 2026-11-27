with open('pages/teacher/teacher.html', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

for i in range(540, 570):
    print(f'{i+1}: {lines[i].rstrip()}')
