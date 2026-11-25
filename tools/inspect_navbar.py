with open('assets/js/navbar.js', 'r', encoding='utf-8') as f:
    text = f.read()

print('Length of navbar.js:', len(text))
for line in text.splitlines():
    if any(k in line.lower() for k in ['search classes', 'seila chan', 'logo', 'portal-header', 'ngis-logo', 'topbar', 'header']):
        print(line[:120])
