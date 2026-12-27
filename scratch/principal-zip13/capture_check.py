from playwright.sync_api import sync_playwright
import json, os, sys

BASE = 'http://127.0.0.1:3000/pages/principal/'
OUT = 'scratch/principal-zip13/check'
os.makedirs(OUT, exist_ok=True)
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal'}));"
PAGES = sys.argv[1:] or ['principal-exams.html']
SIZES = [('desktop', 1440, 900), ('tablet', 768, 1024), ('mobile', 390, 844), ('small', 320, 720)]

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-proxy-server'])
    for slug in PAGES:
        for label, w, h in SIZES:
            ctx = b.new_context(viewport={'width': w, 'height': h})
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.route('**/api/**', lambda route: route.fulfill(status=200, content_type='application/json', body='{}') if route.request.method != 'GET' else route.continue_())
            pg.goto(BASE + slug, wait_until='networkidle', timeout=60000)
            pg.wait_for_timeout(900)
            name = slug.replace('.html', '')
            pg.screenshot(path=f'{OUT}/{name}_{label}.png', full_page=True)
            info = pg.evaluate('''() => ({h1: [...document.querySelectorAll('main h1')].map(h=>h.textContent.trim()),
                ov: document.documentElement.scrollWidth - innerWidth,
                mob: !!document.querySelector('.pe-zip-mob-list'),
                avatars: document.querySelectorAll('.pe-avatar-img').length})''')
            print(slug, label, json.dumps(info), errs[:3])
            ctx.close()
    b.close()
