from playwright.sync_api import sync_playwright
import json

BASE = 'http://127.0.0.1:3000/pages/principal/'
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal'}));"

results, errors, fails = [], [], []

def check(name, cond, extra=None):
    results.append((name, bool(cond)))
    if not cond:
        fails.append((name, extra))

with sync_playwright() as p:
    b = p.chromium.launch()
    pages = [
        ('principal-classes.html', 'classes'),
        ('principal-departments.html', 'depts'),
        ('principal-department-detail.html?id=dept-mat', 'detail'),
    ]
    for slug, kind in pages:
        for label, w, h in [('desktop', 1440, 900), ('tablet', 768, 1024), ('mobile', 390, 844), ('small', 320, 700)]:
            ctx = b.new_context(viewport={'width': w, 'height': h}, accept_downloads=True)
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            pg.on('pageerror', lambda e, k=kind, l=label: errors.append(f'{k}.{l}: {e}'))
            pg.goto(BASE + slug, wait_until='networkidle')
            pg.wait_for_timeout(800)
            m = pg.evaluate('''() => {
              const vis = el => el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0;
              const h1 = document.querySelector('main h1');
              const cs = h1 ? getComputedStyle(h1) : {};
              return {
                ov: document.documentElement.scrollWidth - window.innerWidth,
                h1t: h1 && h1.textContent.trim(), h1f: cs.fontFamily, h1s: cs.fontSize, h1n: document.querySelectorAll('main h1').length,
                backBtn: !!document.querySelector('.ngis-mobile-back-btn, [data-action="ngis-back"], [data-ngis-back-contextual]'),
                burger: !!document.querySelector('[data-action="toggle-sidebar"], .hamburger-btn, .mobile-hamburger-btn'),
              };
            }''')
            print(f'{kind}.{label}', json.dumps(m))
            check(f'{kind}.{label}.no_overflow', m['ov'] <= 0, m)
            check(f'{kind}.{label}.one_h1', m['h1n'] == 1 and m['h1f'].find('Red Hat Text') >= 0, m)
            check(f'{kind}.{label}.nav_controls', m['burger'] and m['backBtn'], m)
            pg.screenshot(path=f'scratch/principal-z4/pe-{kind}-{label}.png', full_page=True)
            ctx.close()

        # interactions on desktop
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        ctx.add_init_script(INIT)
        mutations = []
        def handle_route(route):
            if route.request.method in ('POST', 'PUT', 'DELETE'):
                mutations.append({'url': route.request.url, 'method': route.request.method, 'body': route.request.post_data})
                route.fulfill(status=200, content_type='application/json', body=json.dumps({'status': 'success', 'data': json.loads(route.request.post_data or '{}')}))
            else:
                route.continue_()
        pg = ctx.new_page()
        pg.on('pageerror', lambda e, k=kind: errors.append(f'{k}.interact: {e}'))
        pg.route('**/api/**', handle_route)
        pg.goto(BASE + slug, wait_until='networkidle')
        pg.wait_for_timeout(700)

        if kind == 'classes':
            pg.fill('#classSearchInput', 'zzz_no_match_zzz')
            pg.wait_for_timeout(200)
            check('classes.search_empty', ('No classes' in pg.locator('.pe-table tbody').inner_text()) or ('No records' in pg.locator('.pe-table tbody').inner_text()))
            pg.fill('#classSearchInput', '')
            pg.wait_for_timeout(200)
            # status chip Pending -> 0 pending state
            pg.locator('#statusPillsDesktop button', has_text='Pending').click()
            pg.wait_for_timeout(200)
            check('classes.pending_filter_works', ('No classes' in pg.locator('.pe-table tbody').inner_text()) or ('No records' in pg.locator('.pe-table tbody').inner_text()))
            pg.locator('#statusPillsDesktop button', has_text='All').click()
            pg.wait_for_timeout(200)
            # view students
            pg.locator('.pe-table tbody button.pe-act-btn').first.click()
            pg.wait_for_timeout(700)
            mtxt = pg.locator('#classStudentsModal').inner_text()
            check('classes.view_students_modal', pg.evaluate("!document.getElementById('classStudentsModal').classList.contains('hidden')"))
            check('classes.no_student_id', 'ID:' not in mtxt and '2026-STD' not in mtxt and 'DMO-STD' not in mtxt, mtxt[:300])
            pg.screenshot(path='scratch/principal-z4/pe-classes-modal-students.png')
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(200)
            # Add
            pg.locator('.pe-page-actions .pe-btn:not(.pe-btn--icon)').click()
            pg.wait_for_timeout(300)
            check('classes.add_modal', pg.evaluate("!document.getElementById('editClassModal').classList.contains('hidden')"))
            pg.fill('#editClassName', 'Grade 12Z')
            pg.fill('#editClassGrade', '12')
            pg.fill('#editClassSection', 'Z')
            pg.locator('#editClassModal button[type="submit"]').first.click()
            pg.wait_for_timeout(600)
            post = [m for m in mutations if m['method'] == 'POST']
            check('classes.create_post', len(post) > 0 and 'Grade 12Z' in post[-1]['body'], mutations)

        elif kind == 'depts':
            # group pill filter STEM -> 2 depts on 1 page (5/page)
            pg.locator('#deptGroupPills button', has_text='STEM').click()
            pg.wait_for_timeout(200)
            check('depts.stem_filter', pg.locator('.pe-table tbody tr').count() == 2, pg.locator('.pe-table tbody').inner_text())
            pg.locator('#deptGroupPills button', has_text='All').click()
            pg.wait_for_timeout(200)
            # kebab menu opens
            pg.locator('.pe-table tbody button.pe-act-btn').first.click()
            pg.wait_for_timeout(400)
            pg.screenshot(path='scratch/principal-z4/pe-depts-menu.png')
            # Edit from NGIS_MENU
            edit_clicked = False
            for loc in pg.locator('text=Edit Department').all():
                try:
                    if loc.is_visible():
                        loc.click()
                        edit_clicked = True
                        break
                except Exception:
                    pass
            pg.wait_for_timeout(300)
            check('depts.edit_from_menu', edit_clicked and pg.evaluate("!document.getElementById('editDeptModal').classList.contains('hidden')"))
            pg.keyboard.press('Escape')
            # Add
            pg.locator('.pe-page-actions .pe-btn:not(.pe-btn--icon)').click()
            pg.wait_for_timeout(300)
            pg.fill('#editDeptName', 'Robotics Department')
            pg.fill('#editDeptCode', 'ROB')
            pg.fill('#editDeptHead', 'Dr. Ada Lovelace')
            pg.locator('#editDeptModal button[type="submit"]').first.click()
            pg.wait_for_timeout(500)
            post = [m for m in mutations if m['method'] == 'POST']
            check('depts.create_post', len(post) > 0 and 'Robotics Department' in post[-1]['body'], mutations)
            # eye navigates to detail page
            pg.goto(BASE + 'principal-departments.html', wait_until='networkidle')
            pg.wait_for_timeout(600)
            pg.locator('.pe-table tbody a.pe-act-btn').first.click()
            pg.wait_for_timeout(800)
            check('depts.eye_navigates_detail', 'principal-department-detail.html' in pg.url, pg.url)

        elif kind == 'detail':
            h1t = pg.locator('main h1').inner_text()
            check('detail.h1_is_dept_name', 'Mathematics' in h1t, h1t)
            for tab in ['Teachers', 'Students', 'Subjects', 'Classes']:
                pg.locator('.pe-tab', has_text=tab).click()
                pg.wait_for_timeout(200)
                txt = pg.locator('#detailTabBody').inner_text()
                check(f'detail.tab_{tab}', len(txt) > 10 and ('2026-STD' not in txt and 'DMO-STD' not in txt), txt[:120])
            pg.locator('.pe-tab', has_text='Overview').click()
            pg.locator('button.pe-btn', has_text='Edit Department').click()
            pg.wait_for_timeout(300)
            check('detail.edit_modal_opens', pg.evaluate("!document.getElementById('editDeptModal').classList.contains('hidden')"))
            pg.fill('#editDeptHead', 'Dr. Test Head')
            pg.locator('#editDeptModal button', has_text='Save').last.click()
            pg.wait_for_timeout(500)
            put = [m for m in mutations if m['method'] == 'PUT']
            check('detail.edit_put_sent', len(put) > 0 and 'Dr. Test Head' in put[-1]['body'], mutations)
            ctx.close()
            continue
        ctx.close()
    b.close()

print('TOTAL CHECKS:', len(results), 'FAILURES:', len(fails))
for n, ex in fails:
    print(' FAIL:', n, ex)
print('ERRORS:', errors)
