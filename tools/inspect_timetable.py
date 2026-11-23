from bs4 import BeautifulSoup

with open('pages/student/student-timetable.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')
print('Title:', soup.title.string if soup.title else None)
scripts = [s.get('src') for s in soup.find_all('script') if s.get('src')]
links = [l.get('href') for l in soup.find_all('link') if l.get('rel') == ['stylesheet']]
print('Stylesheets:', links)
print('Scripts:', scripts)

main = soup.find('main')
if main:
    print('Main content children:')
    for child in main.children:
        if child.name:
            print(f'  <{child.name} id="{child.get("id")}" class="{child.get("class")}">')
            # Look inside child
            for sub in child.find_all(recursive=False):
                print(f'    <{sub.name} id="{sub.get("id")}" class="{sub.get("class")}">')
