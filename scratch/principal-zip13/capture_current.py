from playwright.sync_api import sync_playwright
import json, os

BASE = 'http://127.0.0.1:3000/pages/principal/'
OUT = 'scratch/principal-zip13/current'
os.makedirs(OUT, exist_ok=True)
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal'}));"
PAGES = [
    'principal.html',
    'principal-teacher-profiles.html',
    'principal-student-profiles.html',
    'principal-classes.html',
    'principal-departments.html',
    'principal-department-detail.html',
    'principal-teacher-class-assignment.html',
    'principal-timetable-builder.html',
    'principal-exams.html',
    'principal-incident-reports.html',
    'principal-services.html',
    'principal-profile.html',
    'principal-announcements.html',
]

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-proxy-server'])
    for slug in PAGES:
        for label, w, h in [('desktop', 1440, 900), ('mobile', 390, 844)]:
            ctx = b.new_context(viewport={'width': w, 'height': h})
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE + slug, wait_until='networkidle', timeout=60000)
            pg.wait_for_timeout(1000)
            name = slug.replace('.html', '')
            pg.screenshot(path=f'{OUT}/{name}_{label}.png', full_page=True)
            info = pg.evaluate('''() => ({h1: [...document.querySelectorAll('main h1')].map(h=>h.textContent.trim()),
                ov: document.documentElement.scrollWidth - innerWidth,
                root: (document.querySelector('#peRoot')||{}).children ? document.querySelector('#peRoot').children.length : -1})''')
            print(slug, label, json.dumps(info), errs[:3])
            ctx.close()
    b.close()
