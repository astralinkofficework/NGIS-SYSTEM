with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer(r'<aside', text)]
for idx in matches:
    print('--- MATCH ---')
    print(text[idx:idx+500])
