with open('pages/shared/departments.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
articles = re.findall(r'<article class="dept-card[\s\S]*?</article>', text)
print(f'Total dept-card articles: {len(articles)}')

for idx, art in enumerate(articles):
    has_enrolled = 'Enrolled' in art
    has_enter_hub = 'Enter Hub' in art
    print(f'Card {idx+1}: has Enrolled={has_enrolled}, has Enter Hub={has_enter_hub}')

    # Find the footer snippet
    footers = re.findall(r'<div class="pt-3\.5[^>]*>[\s\S]*?</div>', art)
    print(f'  Card {idx+1} footers found: {len(footers)}')
    for f in footers:
        print('   ', f.strip()[:100])
