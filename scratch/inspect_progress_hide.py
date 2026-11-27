with open('assets/js/ngis-router.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(70, 130):
    print(f"{i+1}: {lines[i].rstrip()}")
