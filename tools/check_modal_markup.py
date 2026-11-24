import re

with open(r'pages/student/student-services.html', 'r', encoding='utf-8') as f:
    c = f.read()

for m in re.finditer(r'<div[^>]*id="(mobileNewRequestModal|requestDetailsModal)"[^>]*>', c):
    print('service modal:', m.group(0))

with open(r'pages/student/student-lost-found.html', 'r', encoding='utf-8') as f:
    c2 = f.read()

for m in re.finditer(r'<div[^>]*class="[^"]*(?:modal|backdrop|overlay)[^"]*"[^>]*>', c2):
    print('lost-found modal:', m.group(0))
