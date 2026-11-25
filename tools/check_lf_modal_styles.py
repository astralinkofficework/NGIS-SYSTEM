with open('pages/student/student-lost-found.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'(\.lf-modal[^{]*\{[^}]*\})', text)
for m in matches:
    print(m)
