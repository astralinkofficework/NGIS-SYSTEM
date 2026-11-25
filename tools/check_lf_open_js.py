with open('pages/student/student-lost-found.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'function\s+(?:openReportModal|openDetailModal|closeReportModal)[^{]*\{[^}]*\}', text)
for m in matches:
    print(m)

for line in text.splitlines():
    if 'openReportModal' in line or 'reportModal' in line:
        print(line[:120])
