with open('pages/shared/announcements.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
# Find main tag and its children
main_m = re.search(r'<main[^>]*>(.*?)</main>', text, re.DOTALL)
if main_m:
    main_content = main_m.group(1)
    print("Main content length:", len(main_content))
    # print child divs of main
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(main_content, 'html.parser')
    for c in soup.children:
        if c.name:
            print(f"<{c.name} id='{c.get('id')}' class='{c.get('class')}'>")
