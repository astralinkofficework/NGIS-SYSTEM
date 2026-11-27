import glob, os, re
from bs4 import BeautifulSoup

for f in sorted(glob.glob('pages/teacher/*.html')):
    html = open(f, encoding='utf-8').read()
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.string.strip() if (soup.title and soup.title.string) else 'NO TITLE'
    hero = bool(soup.find(id='heroBanner'))
    h1s = [h.get_text(strip=True) for h in soup.find_all('h1')]
    h2s = [h.get_text(strip=True) for h in soup.find_all('h2')][:3]
    scripts = [s.get('src', '') for s in soup.find_all('script') if s.get('src')]
    hero_cfg = 'HERO_CONFIG' in html
    print(f"=== {os.path.basename(f)} ===")
    print(f"  Title: {title}")
    print(f"  HeroBanner: {hero}, HeroConfig: {hero_cfg}")
    print(f"  h1: {h1s}")
    print(f"  h2: {h2s}")
    print(f"  scripts: {[s for s in scripts if 'hero' in s or 'layout' in s]}")
