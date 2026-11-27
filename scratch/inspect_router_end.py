with open('assets/js/ngis-router.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[-25:]):
    print(f"{i+1}: {l.rstrip()}")
