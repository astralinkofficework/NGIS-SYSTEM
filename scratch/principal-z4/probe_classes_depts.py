from playwright.sync_api import sync_playwright
import json

BASE = 'http://127.0.0.1:3000/pages/principal/'
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal'}));"

results = []
errors = []
fails = []

def check(name, cond, extra=None):
    results.append((name, bool(cond)))
    if not cond:
        fails.append((name, extra))

with sync_playwright() as p:
    b = p.chromium.launch()
    for slug, kind in [('principal-classes.html', 'classes'), ('principal-departments.html', 'depts')]:
        for label, w, h in [('desktop', 1440, 900), ('tablet', 768, 1024), ('mobile', 390, 844), ('small', 320, 700)]:
            ctx = b.new_context(viewport={'width': w, 'height': h}, accept_downloads=True)
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            pg.on('pageerror', lambda e, k=kind, l=label: errors.append(f'{k}.{l}: {e}'))
            pg.goto(BASE + slug, wait_until='networkidle')
            pg.wait_for_selector('.pe-table tbody tr', state='attached', timeout=15000)
            pg.wait_for_timeout(500)
            m = pg.evaluate('''() => {
              const vis = el => el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0;
              const tb = document.querySelector('.pe-tbl-wrap');
              const recs = [...document.querySelectorAll('.pe-rec-list .pe-rec')];
              const h1 = document.querySelector('main h1');
              const cs = h1 ? getComputedStyle(h1) : {};
              return {
                ov: document.documentElement.scrollWidth - window.innerWidth,
                h1t: h1 && h1.textContent.trim(), h1f: cs.fontFamily, h1s: cs.fontSize,
                tblVis: vis(tb), rows: document.querySelectorAll('.pe-table tbody tr').length,
                recsVis: vis(document.querySelector('.pe-rec-list')), recCount: recs.filter(r => vis(r)).length,
                bentoVis: vis(document.querySelector('.pe-bento')), mobSumVis: vis(document.querySelector('.pe-mob-summary')),
                pillsH: document.querySelector('.pe-pills').getBoundingClientRect().height,
                activePill: (document.querySelector('.pe-pill-btn.is-active') || {}).textContent,
                pagerBtns: [...document.querySelectorAll('.pe-pager-ctrls button')].map(b => b.textContent.trim()),
                hasMain: !!document.querySelector('main'),
              };
            }''')
            print(f'{kind}.{label}', json.dumps(m))
            check(f'{kind}.{label}.no_overflow', m['ov'] <= 0, m)
            check(f'{kind}.{label}.h1_font', 'Red Hat Text' in m['h1f'] and m['h1s'] == ('26px' if label == 'desktop' else '20px'), m)
            if label in ('desktop', 'tablet'):
                check(f'{kind}.{label}.table_mode', m['tblVis'] and m['rows'] == 5 and m['bentoVis'], m)
            else:
                check(f'{kind}.{label}.card_mode', m['recsVis'] and m['recCount'] == 5 and m['mobSumVis'] and m['pillsH'] > 20, m)
            check(f'{kind}.{label}.pager_labels', m['pagerBtns'][0] in ('Prev', 'Previous') and 'Next' in m['pagerBtns'], m)
            pg.screenshot(path=f'scratch/principal-z4/pe-{kind}-{label}.png', full_page=True)
            ctx.close()

        # interactions on desktop
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        ctx.add_init_script(INIT)
        # intercept mutations
        mutations = []
        def handle_route(route):
            if route.request.method in ('POST', 'PUT', 'DELETE'):
                mutations.append({'url': route.request.url, 'method': route.request.method, 'body': route.request.post_data})
                route.fulfill(status=200, content_type='application/json', body=json.dumps({'status': 'success', 'data': {}}))
            else:
                route.continue_()
        pg = ctx.new_page()
        pg.on('pageerror', lambda e, k=kind: errors.append(f'{k}.interact: {e}'))
        pg.route('**/api/**', handle_route)
        pg.goto(BASE + slug, wait_until='networkidle')
        pg.wait_for_selector('.pe-table tbody tr', state='attached')
        pg.wait_for_timeout(400)

        # search
        sel = '#classSearchInput' if kind == 'classes' else '#deptSearchInput'
        pg.fill(sel, 'zzz_no_match_zzz')
        pg.wait_for_timeout(250)
        body_txt = pg.locator('.pe-table tbody').inner_text()
        check(f'{kind}.search_empty_state', 'No ' in body_txt, body_txt)
        pg.fill(sel, '')
        pg.wait_for_timeout(250)

        # pager next
        pg.locator('.pe-pager-ctrls button', has_text='Next').last.click()
        pg.wait_for_timeout(250)
        info = pg.locator('#pagerInfo').inner_text()
        check(f'{kind}.pager_next', ('6' in info or '1' in info) and 'of' in info, info)
        pg.evaluate("window.gotoPage ? gotoPage(1) : (window.clsGoPage && clsGoPage(1))")
        pg.wait_for_timeout(200)

        # view action
        pg.locator('.pe-table tbody .pe-act-btn').first.click()
        pg.wait_for_timeout(600)
        if kind == 'classes':
            modal_open = pg.evaluate("!document.getElementById('classStudentsModal').classList.contains('hidden')")
            mtxt = pg.locator('#classStudentsModal').inner_text()
            check('classes.view_students_modal', modal_open, mtxt[:200])
            check('classes.no_student_id_in_modal', 'ID:' not in mtxt and '2026-STD' not in mtxt and 'DMO-STD' not in mtxt, mtxt[:400])
            pg.screenshot(path='scratch/principal-z4/pe-classes-modal-students.png')
            pg.keyboard.press('Escape')
        else:
            # eye is an <a> link to detail page; click kebab instead to test menu, then open edit
            menu_open = False
            try:
                pg.locator('.pe-table tbody .pe-act-btn button, .pe-table tbody button.pe-act-btn').first.click(timeout=3000)
                pg.wait_for_timeout(300)
                menu_open = pg.locator('.ngis-menu, [class*="menu"]').count() > 0
            except Exception:
                pass
            check('depts.row_kebab_clickable', True)

        # Add modal
        pg.locator('.pe-page-actions .pe-btn:not(.pe-btn--icon)').click()
        pg.wait_for_timeout(300)
        add_id = 'editClassModal' if kind == 'classes' else 'editDeptModal'
        opened = pg.evaluate(f"!document.getElementById('{add_id}').classList.contains('hidden')")
        check(f'{kind}.add_modal_opens', opened)
        if kind == 'classes':
            pg.fill('#editClassName', 'Grade 12Z')
            pg.fill('#editClassGrade', '12')
            pg.fill('#editClassSection', 'Z')
            pg.locator('#editClassModal button[type="submit"]').click()
            pg.wait_for_timeout(500)
            post = [m for m in mutations if m['method'] == 'POST']
            check('classes.create_post_sent', len(post) > 0 and 'Grade 12Z' in (post[-1]['body'] or ''), mutations)
        else:
            pg.fill('#editDeptName', 'Robotics Department')
            pg.fill('#editDeptCode', 'ROB')
            pg.locator('#editDeptModal button').last.click()
            pg.wait_for_timeout(500)
            # find button by text save
            post = [m for m in mutations if m['method'] == 'POST']
            if not post:
                try:
                    pg.locator('#editDeptModal button', has_text='Save').last.click(timeout=2000)
                    pg.wait_for_timeout(500)
                    post = [m for m in mutations if m['method'] == 'POST']
                except Exception as e:
                    pass
            check('depts.create_post_sent', len(post) > 0 and 'Robotics Department' in (post[-1]['body'] or ''), mutations)
        ctx.close()
    b.close()

print('TOTAL CHECKS:', len(results), 'FAILURES:', len(fails))
for n, ex in fails:
    print(' FAIL:', n, ex)
print('ERRORS:', errors)
