import glob
for ext in ['assets/css/*.css', 'assets/js/*.js', 'pages/*/*.html']:
    for p in glob.glob(ext):
        with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
            txt = fp.read()
            if 'announcements' in txt:
                for line in txt.split('\n'):
                    if 'data-page' in line and 'announcements' in line:
                        print(p, '-->', line.strip())
