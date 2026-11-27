import os
import re

js_files = []
for root, dirs, files in os.walk('assets/js'):
    for f in files:
        if f.endswith('.js'):
            js_files.append(os.path.join(root, f))

progress_matches = []
nav_matches = []
spa_matches = []

for p in js_files:
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()
    if 'ngisProgress' in text:
        progress_matches.append(p)
    if 'NGISNav' in text or 'ngis-spa' in text:
        nav_matches.append(p)
    if 'navigate' in text and ('pushState' in text or 'fetch(' in text):
        spa_matches.append(p)

print("Files with ngisProgress:", progress_matches)
print("Files with NGISNav or ngis-spa:", nav_matches)
print("Files with SPA navigation logic:", spa_matches)
