import os
import glob

pages = glob.glob('pages/student/*.html') + glob.glob('pages/shared/*.html')
for p in pages:
    with open(p, 'r', encoding='utf-8') as f:
        html = f.read()
    has_hero_banner = 'id="heroBanner"' in html or 'id=\"heroBanner\"' in html
    has_hero = 'class="hero' in html or 'class=\"hero' in html
    has_hero_body = 'hero-body' in html
    print(f"{p}: heroBanner={has_hero_banner}, has_hero={has_hero}, has_hero_body={has_hero_body}")
