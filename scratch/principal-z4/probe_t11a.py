from playwright.sync_api import sync_playwright
import json
BASE = 'http://127.0.0.1:3000/pages/principal/'
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal'}));"
res, errs = [], []
def check(n, c, x=None):
    res.append((n, bool(c)))
    if not c: errs.append((n, x))
with sync_playwright() as p:
    b = p.chromium.launch()
    # mobile timetable: check search input exists, filter chips, slot cards
    ctx = b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    pg.goto(BASE+'principal-timetable-builder.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
    m = pg.evaluate('''() => ({
      search: !!document.getElementById('zipMobSlotSearch'),
      chips: [...document.querySelectorAll('[data-act="zip-mob-filter"]')].map(b=>b.textContent.trim()),
      slots: document.querySelectorAll('.pe-ks-slot').length,
      days: document.querySelectorAll('[data-act="set-mobile-day"]').length,
      modes: [...document.querySelectorAll('[data-act="set-view-mode"]')].map(b=>b.textContent.trim()),
      dock: !!document.querySelector('.ngis-bottom-dock, .bottom-nav, [class*="bottom-nav"]'),
    })''')
    print('TT mobile', json.dumps(m))
    check('tt.mob.search', m['search'], m)
    check('tt.mob.chips', len(m['chips'])==3, m)
    check('tt.mob.slots', m['slots']>0, m)
    check('tt.mob.days', m['days']>=5, m)
    # click day Tue
    pg.click('[data-act="set-mobile-day"]:nth-of-type(1)')
    pg.wait_for_timeout(600)
    m2 = pg.evaluate('''() => ({active: document.querySelector('[data-act="set-mobile-day"].is-active')?.textContent.trim(), slots: document.querySelectorAll('.pe-ks-slot').length})''')
    print('after day click', json.dumps(m2)); check('tt.mob.day_switch', m2['slots']>0, m2)
    # type in search
    pg.fill('#zipMobSlotSearch', '07:00')
    pg.wait_for_timeout(500)
    m3 = pg.evaluate('''() => ({q: document.getElementById('zipMobSlotSearch')?.value, slots: document.querySelectorAll('.pe-ks-slot').length})''')
    print('after search', json.dumps(m3)); check('tt.mob.search_filters', m3['slots']>0 and m3['slots']<m['slots'], m3)
    ctx.close()
    b.close()
print('FAILS:', errs)
print('PASS', sum(1 for _,c in res if c), '/', len(res))
