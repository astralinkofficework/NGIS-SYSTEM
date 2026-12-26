import io, os, re, glob
SRC = 'scratch/stitch-z4b/stitch_modern_responsive_ui_redesign'
OUT = 'scratch/principal-z4/zip-main'
os.makedirs(OUT, exist_ok=True)
TARGETS = ['incident_reports','incident_report_detail','student_service_requests',
           'service_request_detail','school_announcements','announcement_detail','publish_announcement']
for d in sorted(os.listdir(SRC)):
    if not any(d.startswith(t) for t in TARGETS): continue
    code = os.path.join(SRC, d, 'code.html')
    if not os.path.exists(code): continue
    s = io.open(code, encoding='utf-8').read()
    # take the first <main ...> ... </main>
    m = re.search(r'<main\b.*?</main>', s, re.S)
    body = m.group(0) if m else s
    out = os.path.join(OUT, d + '.html')
    io.open(out, 'w', encoding='utf-8').write(body)
    print(d, len(body))
