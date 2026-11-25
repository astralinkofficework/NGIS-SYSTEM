with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

start_pos = text.find('/* ── 6b. Hero Surface Contrast Adaptation')
import re
comments = [m.group(0) for m in re.finditer(r'/\* ── \d+[a-z]?\.[^*]+\*/', text[start_pos:])]
print('Comments after 6b:')
for c in comments[:8]:
    print(' ', c)
