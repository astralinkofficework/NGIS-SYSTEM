import os, re

for root, dirs, files in os.walk('pages'):
    for f in files:
        if f.endswith('.html'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8') as fh:
                html = fh.read()
            has_herobanner = 'id="heroBanner"' in html or "id='heroBanner'" in html
            has_hero_body = 'class="hero-body"' in html or 'hero-body' in html
            if has_herobanner or has_hero_body:
                print(f'{p}: heroBanner={has_herobanner}, hero-body={has_hero_body}')
