with open('pages/student/student-services.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'<header id=["\']heroBanner["\'][^>]*>(.*?)</header>', text, re.DOTALL)
if m:
    print('heroBanner in student-services.html:')
    print(m.group(0)[:1500])
