with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

print('Length of navbar.css:', len(text))
for line in text.splitlines():
    if any(k in line.lower() for k in ['ngis-nav-brand-wrap', 'ngis-nav-left', 'collapse', 'sidebar', 'brand-crest', 'brand-text']):
        print(line[:120])
