from playwright.sync_api import sync_playwright
import json, sys
BASE = 'http://127.0.0.1:3000/pages/principal/'
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal'}));"
targets = sys.argv[1:] or ['principal-teacher-class-assignment.html', 'principal-timetable-builder.html']
with sync_playwright() as p:
    b = p.chromium.launch()
    for slug in targets:
        for label, w, h in [('desktop', 1440, 900), ('mobile', 390, 844)]:
            ctx = b.new_context(viewport={'width': w, 'height': h})
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
            pg.goto(BASE + slug, wait_until='networkidle')
            pg.wait_for_timeout(1200)
            name = slug.replace('.html', '')
            tag = 'assign' if 'assignment' in name else ('tt' if 'timetable' in name else name)
            pg.screenshot(path=f'scratch/principal-z4/t11-{tag}-{label}.png', full_page=True)
            info = pg.evaluate('''() => ({h1: [...document.querySelectorAll('main h1')].map(h => h.textContent.trim()), ov: document.documentElement.scrollWidth - window.innerWidth,
              ks: document.querySelector('#ks-root') && document.querySelector('#ks-root').children.length,
              txt: (document.querySelector('#ks-root')||{}).innerText ? document.querySelector('#ks-root').innerText.slice(0,300) : ''})''')
            print(slug, label, json.dumps(info), errs[:6])
            ctx.close()
    b.close()
