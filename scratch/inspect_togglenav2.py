with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[3390:3450]):
    print(f"{i+3391}: {l.rstrip()}")
