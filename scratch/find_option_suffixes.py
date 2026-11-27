import glob, re
from bs4 import BeautifulSoup

for p in glob.glob('pages/**/*.html', recursive=True):
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
    if re.search(r'\((Selected|Active|Current)\)', content):
        soup = BeautifulSoup(content, 'html.parser')
        options = soup.find_all('option')
        matches = [o for o in options if o.string and re.search(r'\((Selected|Active|Current)\)', o.string)]
        if matches:
            print(f"=== {p} ===")
            for o in matches:
                parent_id = o.parent.get('id', '') if o.parent else ''
                print(f"  Option: '{o.string.strip()}' in select #{parent_id}")
