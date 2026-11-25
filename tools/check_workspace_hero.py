with open('pages/student/student.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'(\.workspace-hero[^{]*\{[^}]*\})', text)
for m in matches:
    print(m)

with open('pages/student/css/hero.css', 'r', encoding='utf-8') as f:
    text2 = f.read()
matches2 = re.findall(r'(\.workspace-hero[^{]*\{[^}]*\})', text2)
for m in matches2:
    print(m)
