with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'([^{}]*hero[^{}]*\{[^}]*\})', text, re.IGNORECASE)
for m in matches[:15]:
    print('---')
    print(m.strip())
