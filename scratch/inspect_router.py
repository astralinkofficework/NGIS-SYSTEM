with open('assets/js/ngis-router.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines in ngis-router.js: {len(lines)}")
for i, l in enumerate(lines[:60]):
    print(f"{i+1}: {l.rstrip()}")
