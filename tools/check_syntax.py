with open(r'assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    c = f.read()

idx = c.find('STUDENT PORTAL UNIVERSAL MODAL BACKDROP STANDARD')
print('Index in ui-cleanup.css:', idx)
print(c[idx-200:idx+300])
