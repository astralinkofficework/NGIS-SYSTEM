with open('pages/shared/announcements.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re

for fn in ['renderHero', 'renderMagazine', 'renderWidgets']:
    idx = text.find('function ' + fn)
    if idx != -1:
        print(f"=== {fn} ===")
        print(text[idx:idx+1200])
        print("...")
