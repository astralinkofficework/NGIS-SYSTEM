import glob
import re

for p in sorted(glob.glob('pages/teacher/*.html')):
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        c = f.read()
    hero_scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]*hero\.js[^\'"]*)[\'"]', c)
    print(f"{p}: {hero_scripts}")
