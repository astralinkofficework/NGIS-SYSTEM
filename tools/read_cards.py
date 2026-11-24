with open(r'pages/shared/departments.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(160, 480):
    print(f"{i+1}: {lines[i]}", end='')
