from bs4 import BeautifulSoup

with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')
col_main = soup.find(class_='col-main')
if col_main:
    print('col-main children:')
    for c in col_main.children:
        if c.name:
            print(f'<{c.name} id="{c.get("id")}" class="{c.get("class")}">')
            headers = c.find_all(['h1', 'h2', 'h3', 'h4'])
            for h in headers:
                print(f'   {h.name}: {h.text.strip()}')

# Also let's inspect inline scripts or other elements in student-timetable.html
scripts = soup.find_all('script')
print(f"\nTotal scripts: {len(scripts)}")
for i, s in enumerate(scripts):
    if not s.get('src'):
        print(f"Inline script #{i} (len {len(s.text)}):")
        print(s.text[:400])
        print("...")
