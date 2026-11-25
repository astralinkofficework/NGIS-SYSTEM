with open('pages/shared/departments.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
articles = re.findall(r'<article class="dept-card[\s\S]*?</article>', text)
print('=== Card 1 Full ===')
print(articles[0])
