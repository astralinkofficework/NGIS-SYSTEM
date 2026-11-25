import glob

for f in glob.glob('assets/js/*.js') + glob.glob('pages/student/**/*.js', recursive=True):
    with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
        txt = fp.read()
    if 'hidden' in txt:
        for line in txt.splitlines():
            if 'hidden' in line and ('modal' in line or 'Modal' in line or 'overlay' in line):
                print(f"{f}: {line.strip()}")
