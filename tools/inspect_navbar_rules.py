with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'(\.ngis-navbar[^{]*\{[^}]*\})', text)
for m in matches[:10]:
    print('---')
    print(m)
