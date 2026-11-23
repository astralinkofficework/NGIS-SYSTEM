import re
from bs4 import BeautifulSoup

def inspect_page(path):
    print("=== INSPECTING:", path, "===")
    with open(path, 'r', encoding='utf-8') as f:
        html = f.read()
    soup = BeautifulSoup(html, 'html.parser')
    scripts = [s.get('src') for s in soup.find_all('script') if s.get('src')]
    links = [l.get('href') for l in soup.find_all('link') if l.get('rel') == ['stylesheet']]
    print("Stylesheets:")
    for l in links:
        print("  ", l)
    print("Scripts:")
    for s in scripts:
        print("  ", s)
    main = soup.find('main')
    if main:
        print("Main children tags:")
        for c in main.children:
            if c.name:
                print(f"   <{c.name} id='{c.get('id')}' class='{c.get('class')}'>")

for p in ['pages/student/student-services.html', 'pages/student/student-attendance.html', 'pages/student/student-calendar.html', 'pages/shared/announcements.html']:
    inspect_page(p)
