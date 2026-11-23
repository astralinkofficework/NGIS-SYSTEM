with open('assets/css/hero.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
for m in re.finditer(r'([^{}]*hero-main[^{}]*\{[^}]*\})', text):
    print(m.group(0)[:500])
    print("="*40)
