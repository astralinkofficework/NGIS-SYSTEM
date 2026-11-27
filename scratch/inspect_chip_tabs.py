with open('assets/js/chip-nav.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(60, 150):
    print(f"{i+1}: {lines[i].rstrip()}")
