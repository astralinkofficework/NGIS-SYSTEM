with open('assets/js/ngis-router.js', 'r', encoding='utf-8') as f:
    text = f.read()

for i, l in enumerate(text.splitlines()[-60:]):
    print(f"{i+1}: {l}")
