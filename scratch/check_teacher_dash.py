import re

with open('pages/teacher/teacher.html', 'r', encoding='utf-8') as f:
    text = f.read()

m = re.search(r'HERO_CONFIG\s*=\s*\{([^}]+)\}', text)
if m:
    print('HERO_CONFIG:\n', m.group(1))

idx = text.find('id="heroBanner"')
if idx != -1:
    print('heroBanner context:\n', text[idx-20:idx+150])
