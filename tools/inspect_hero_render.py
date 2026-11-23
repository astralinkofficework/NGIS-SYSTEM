with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer(r'heroBanner|hero-main|hero-body', text)]
for idx in matches[:10]:
    print("--- MATCH AT", idx)
    print(text[max(0, idx - 100):min(len(text), idx + 300)])
