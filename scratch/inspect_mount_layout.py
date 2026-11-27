with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(2310, 2370):
    print(f"{i+1}: {lines[i].rstrip()}")
