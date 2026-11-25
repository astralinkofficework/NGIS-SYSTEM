with open('pages/student/css/workspace.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'(\.workspace-hero[^{]*\{[^}]*\})', text)
for m in matches[:5]:
    print(m)
