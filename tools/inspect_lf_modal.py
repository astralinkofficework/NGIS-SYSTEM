with open('pages/student/student-lost-found.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.finditer(r'class=[\'"][^\'"]*(?:modal|overlay|backdrop)[^\'"]*[\'"]', text)
for m in matches:
    start = max(0, text.rfind('<', 0, m.start()))
    end = min(len(text), text.find('>', m.end()) + 1)
    print(text[start:end])
