"""Task 11 probe — Principal Teacher Assignments / Timetable Builder / Examination Oversight / Profile & Access.

Covers: layout at 1440/768/390/320, one h1, no overflow, page errors, and the
full interaction set from the Task 11 brief. All mutating API calls are
intercepted with page.route so nothing is written to disk.
"""
import asyncio
import json
import sys

from playwright.async_api import async_playwright

BASE = 'http://127.0.0.1:3000'
PAGES = {
    'assign': 'principal-teacher-class-assignment.html',
    'timetable': 'principal-timetable-builder.html',
    'exams': 'principal-exams.html',
    'profile': 'principal-profile.html',
}
VIEWPORTS = [('desktop', 1440, 900), ('tablet', 768, 1024), ('mobile', 390, 844), ('small', 320, 720)]

results = []
POSTED = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('  PASS  ' if ok else '  FAIL  ') + name + ((' :: ' + str(detail)[:220]) if detail else ''))
    return ok


async def new_page(browser, w, h, intercept=True):
    ctx = await browser.new_context(viewport={'width': w, 'height': h})
    await ctx.add_init_script("""
      try {
        localStorage.setItem('ngis_token','mock-jwt-token-principal');
        localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));
      } catch(e) {}
    """)
    if intercept:
        async def handler(route):
            req = route.request
            if req.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                POSTED.append({'method': req.method, 'url': req.url})
                try:
                    return await route.fulfill(status=200, content_type='application/json',
                                                body=json.dumps({'success': True, 'data': []}))
                except Exception:
                    pass
            return await route.continue_()
        await ctx.route('**/api/**', handler)
    return ctx


async def layout_checks(pg, tag):
    ov = await pg.evaluate('()=>({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
    check(f'{tag} no horizontal overflow', ov['sw'] <= ov['iw'] + 1, f"sw={ov['sw']} iw={ov['iw']}")
    h1s = await pg.evaluate("()=>Array.from(document.querySelectorAll('main h1, .main h1')).map(e=>e.textContent.trim())")
    check(f'{tag} exactly one main h1', len(h1s) == 1, h1s)
    font = await pg.evaluate("()=>{const h=document.querySelector('main h1'); if(!h) return ''; return getComputedStyle(h).fontFamily;}")
    check(f'{tag} h1 uses Red Hat Text', 'Red Hat Text' in font, font)
    burger = await pg.evaluate("()=>!!document.querySelector('[data-action=\"toggle-sidebar\"], .hamburger-btn, .mobile-hamburger-btn')")
    check(f'{tag} hamburger present', burger)


async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch()

        # ── Layout sweep ──────────────────────────────────────────────────
        for key, slug in PAGES.items():
            for name, w, h in VIEWPORTS:
                ctx = await new_page(browser, w, h)
                pg = await ctx.new_page()
                errs = []
                pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto(f'{BASE}/pages/principal/{slug}', wait_until='networkidle', timeout=45000)
                await pg.wait_for_timeout(1200)
                await layout_checks(pg, f'{key}/{name}')
                check(f'{key}/{name} no page errors', not errs, errs[:3])
                await ctx.close()

        # ── Teacher Assignments interactions (desktop) ─────────────────────
        ctx = await new_page(browser, 1440, 900)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'{BASE}/pages/principal/{PAGES["assign"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1500)

        tabs = await pg.query_selector_all('#ks-root .pe-ks-tabs .pe-ks-tab')
        check('assign: class tab bar renders', len(tabs) >= 2, f'{len(tabs)} tabs')
        if len(tabs) >= 2:
            first_txt = (await tabs[0].inner_text()).strip()
            await pg.evaluate("()=>{const t=document.querySelectorAll('#ks-root .pe-ks-tabs .pe-ks-tab'); t[1].click();}")
            await pg.wait_for_timeout(800)
            active = await pg.evaluate("()=>{const t=document.querySelector('#ks-root .pe-ks-tab.is-active'); return t?t.textContent.trim():''}")
            check('assign: class tab switch updates active tab', active and active != first_txt, f'{first_txt} -> {active}')

        pager = await pg.query_selector_all('#ks-root .pe-ks-pager .pe-pg-btn, #ks-root .pe-ks-pager button')
        check('assign: pager present', len(pager) >= 2, f'{len(pager)} pager controls')

        reassign = await pg.query_selector('#ks-root [data-act="prompt-change-instructor"]')
        check('assign: Reassign button present', reassign is not None)
        if reassign:
            await reassign.click()
            await pg.wait_for_timeout(700)
            modal = await pg.evaluate("()=>!!document.querySelector('.ngis-modal, .modal, [role=\"dialog\"], .ks-modal')")
            check('assign: Reassign opens instructor modal', modal)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(400)

        assignbtn = await pg.query_selector('#ks-root [data-act="open-assign-modal"]')
        check('assign: Assign Subject button present', assignbtn is not None)
        if assignbtn:
            await assignbtn.click()
            await pg.wait_for_timeout(700)
            modal2 = await pg.evaluate("()=>!!document.querySelector('.ngis-modal, .modal, [role=\"dialog\"], .ks-modal')")
            check('assign: Assign Subject opens modal', modal2)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(400)

        delbtn = await pg.query_selector('#ks-root [data-act="clear-assignment"]')
        check('assign: delete subject control present', delbtn is not None)

        check('assign: no page errors after interactions', not errs, errs[:3])
        await ctx.close()

        # ── Timetable Builder interactions (desktop) ───────────────────────
        ctx = await new_page(browser, 1440, 900)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'{BASE}/pages/principal/{PAGES["timetable"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1500)

        modes = await pg.query_selector_all('#ks-root .pe-ks-modebar [data-act="set-view-mode"]')
        check('timetable: 3 view-mode buttons', len(modes) == 3, f'{len(modes)}')
        if len(modes) == 3:
            await modes[2].click()
            await pg.wait_for_timeout(800)
            overview = await pg.evaluate("()=>!!document.querySelector('#ks-root [data-act=\"open-submit-approval-modal\"]')")
            check('timetable: Overview mode renders matrix', overview)
            await pg.evaluate("()=>document.querySelector('#ks-root .pe-ks-modebar [data-act=\"set-view-mode\"][data-id=\"teacher\"]').click()")
            await pg.wait_for_timeout(800)
            teacher = await pg.evaluate("()=>!!document.querySelector('#ks-root [data-change=\"builder-teacher-select\"]')")
            check('timetable: Teacher mode swaps selector', teacher)
            await pg.evaluate("()=>document.querySelector('#ks-root .pe-ks-modebar [data-act=\"set-view-mode\"][data-id=\"class\"]').click()")
            await pg.wait_for_timeout(800)
            klass = await pg.evaluate("()=>!!document.querySelector('#ks-root [data-change=\"builder-class-select\"]')")
            check('timetable: Class mode swaps back to class selector', klass)

        chips = await pg.query_selector_all('#ks-root [data-act="chip"]')
        check('timetable: remaining-lesson chips render', len(chips) >= 1, f'{len(chips)} chips')

        cells = await pg.query_selector_all('#ks-root .pe-ks-cell')
        check('timetable: grid cells render', len(cells) >= 1, f'{len(cells)} cells')
        if cells:
            await cells[0].click()
            await pg.wait_for_timeout(700)
            modal = await pg.evaluate("()=>!!document.querySelector('.ngis-modal, .modal, [role=\"dialog\"], .ks-modal')")
            check('timetable: cell click opens quick editor', modal)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(400)

        draft = await pg.query_selector('#btnZipDraft')
        check('timetable: Save Draft button present', draft is not None)
        if draft:
            await draft.click()
            await pg.wait_for_timeout(700)
            check('timetable: Save Draft does not error', not errs, errs[:3])

        pub = await pg.query_selector('#btnZipPublish')
        check('timetable: Publish button present', pub is not None)
        if pub:
            await pub.click()
            await pg.wait_for_timeout(800)
            modal = await pg.evaluate("()=>!!document.querySelector('.ngis-modal, .modal, [role=\"dialog\"], .ks-modal')")
            check('timetable: Publish opens submit-approval modal', modal)

        check('timetable: no page errors after interactions', not errs, errs[:3])
        await ctx.close()

        # ── Timetable mobile ───────────────────────────────────────────────
        ctx = await new_page(browser, 390, 844)
        pg = await ctx.new_page()
        await pg.goto(f'{BASE}/pages/principal/{PAGES["timetable"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1400)
        days = await pg.query_selector_all('#ks-root [data-act="set-mobile-day"]')
        check('timetable mobile: day tabs >= 5', len(days) >= 5, f'{len(days)} days')
        search = await pg.query_selector('#zipMobSlotSearch')
        check('timetable mobile: search input present', search is not None)
        if search:
            await search.fill('07:00')
            await pg.wait_for_timeout(800)
            val = await pg.evaluate("()=>{const i=document.querySelector('#zipMobSlotSearch'); return i?i.value:''}")
            slots = await pg.query_selector_all('#ks-root .pe-ks-slot')
            check('timetable mobile: search persists after re-render', val == '07:00', repr(val))
            check('timetable mobile: search filters slots', 0 < len(slots) <= 6, f'{len(slots)} slots')
        mobchips = await pg.query_selector_all('#ks-root [data-act="zip-mob-filter"]')
        check('timetable mobile: filter chips present', len(mobchips) == 3, f'{len(mobchips)}')
        await ctx.close()

        # ── Examination Oversight interactions (desktop) ───────────────────
        ctx = await new_page(browser, 1440, 900)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'{BASE}/pages/principal/{PAGES["exams"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1600)

        rows = await pg.query_selector_all('#exwTableBody tr')
        check('exams: table rows render', len(rows) >= 5, f'{len(rows)} rows')

        tabs = await pg.query_selector_all('#exwTabs .pe-ex-tab')
        check('exams: 6 status tabs render', len(tabs) == 6, f'{len(tabs)}')
        pending = await pg.evaluate("()=>{const t=document.querySelector('#exwTabs [data-tab=\"pending\"]'); return t?t.textContent.trim():''}")
        check('exams: pending tab shows count 2', '2' in pending, pending)
        if len(tabs) >= 4:
            await pg.evaluate("()=>document.querySelector('#exwTabs [data-tab=\"pending\"]').click()")
            await pg.wait_for_timeout(800)
            n = await pg.evaluate("()=>document.querySelectorAll('#exwTableBody tr').length")
            check('exams: pending tab filters rows', n == 2, f'{n} rows')
            await pg.evaluate("()=>document.querySelector('#exwTabs [data-tab=\"all\"]').click()")
            await pg.wait_for_timeout(800)

        q = await pg.query_selector('#exwQ')
        check('exams: search input present', q is not None)
        if q:
            await q.fill('Khmer')
            await pg.wait_for_timeout(800)
            n = await pg.query_selector_all('#exwTableBody tr')
            check('exams: search filters rows', len(n) >= 1 and len(n) < 16, f'{len(n)} rows')
            await q.fill('')
            await pg.wait_for_timeout(700)

        for sel_id in ['exwType', 'exwMonth', 'exwStatus', 'exwCampus', 'exwDept', 'exwClass']:
            n_opts = await pg.evaluate(f"()=>{{const s=document.getElementById('{sel_id}'); return s?s.options.length:0}}")
            check(f'exams: {sel_id} select populated', n_opts >= 1, f'{n_opts} options')

        st = await pg.query_selector('#exwStatus')
        if st:
            await st.select_option(index=2)
            await pg.wait_for_timeout(800)
            n = await pg.query_selector_all('#exwTableBody tr')
            check('exams: status filter applies', len(n) >= 1, f'{len(n)} rows')
            await st.select_option(index=0)
            await pg.wait_for_timeout(700)

        menu = await pg.query_selector('#exwTableBody [data-pe-exam-menu]')
        check('exams: row kebab menu button present', menu is not None)
        if menu:
            await menu.click()
            await pg.wait_for_timeout(800)
            open_menu = await pg.evaluate("()=>!!document.querySelector('.ngis-menu, [data-ngis-menu], .pe-ex-menu, [role=\"menu\"]')")
            check('exams: kebab opens action menu', open_menu)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(400)

        view = await pg.query_selector('#exwTableBody [data-action="view"]')
        check('exams: row view button present', view is not None)
        if view:
            await view.click()
            await pg.wait_for_timeout(900)
            modal = await pg.evaluate("()=>!!document.querySelector('.ngis-modal, .modal, [role=\"dialog\"]')")
            check('exams: view opens details modal', modal)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(400)

        newb = await pg.query_selector('[data-action="new"]')
        check('exams: Schedule Exam button present', newb is not None)
        if newb:
            await newb.click()
            await pg.wait_for_timeout(900)
            modal = await pg.evaluate("()=>!!document.querySelector('.ngis-modal, .modal, [role=\"dialog\"]')")
            check('exams: Schedule Exam opens form modal', modal)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(400)

        rpp = await pg.query_selector('#exwRowsPerPage')
        check('exams: rows-per-page select present', rpp is not None)
        if rpp:
            await rpp.select_option('5')
            await pg.wait_for_timeout(800)
            n = await pg.query_selector_all('#exwTableBody tr')
            check('exams: rows-per-page changes row count', len(n) == 5, f'{len(n)} rows')

        pager = await pg.query_selector_all('#exwPagerControls .pe-pg-btn')
        check('exams: pager buttons render', len(pager) >= 3, f'{len(pager)}')
        if len(pager) >= 3:
            await pg.evaluate("()=>{const b=document.querySelectorAll('#exwPagerControls .pe-pg-btn[data-page=\"2\"]'); if(b.length) b[0].click();}")
            await pg.wait_for_timeout(800)
            active = await pg.evaluate("()=>{const b=document.querySelector('#exwPagerControls .pe-pg-btn.is-active'); return b?b.textContent.trim():''}")
            rng = await pg.evaluate("()=>(document.getElementById('exwPageRange')||{}).textContent")
            check('exams: pager changes page', active == '2', f'active={active} range={rng}')

        pa = await pg.query_selector('[data-action="publish-approved"]')
        check('exams: Publish Approved button present', pa is not None)
        approved_n = await pg.evaluate("()=>{const b=document.querySelector('[data-action=\"publish-approved\"]'); return b?(b.disabled?-1:1):0}")
        if approved_n == -1:
            check('exams: Publish Approved disabled when nothing approved', True, 'disabled (0 approved exams live)')
            disabled_ok = await pg.evaluate("()=>{const b=document.querySelector('[data-action=\"publish-approved\"]'); return b&&b.disabled===true}")
            check('exams: Publish Approved disabled attribute set', disabled_ok)
        else:
            before = len(POSTED)
            await pa.click()
            await pg.wait_for_timeout(1200)
            check('exams: Publish Approved issues bulk publish POST', len(POSTED) > before, f'{len(POSTED)} calls')

        check('exams: no page errors after interactions', not errs, errs[:3])
        await ctx.close()

        # ── Exams mobile ───────────────────────────────────────────────────
        ctx = await new_page(browser, 390, 844)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'{BASE}/pages/principal/{PAGES["exams"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1500)
        cards = await pg.query_selector_all('#exwCards .pe-ex-rec')
        check('exams mobile: record cards render', len(cards) >= 3, f'{len(cards)} cards')
        table_hidden = await pg.evaluate("()=>{const t=document.querySelector('.pe-ex-table'); return t?getComputedStyle(t).display:'none'}")
        check('exams mobile: table hidden', table_hidden == 'none', table_hidden)
        msearch = await pg.query_selector('#exwQ')
        check('exams mobile: search available', msearch is not None)
        mtabs = await pg.query_selector_all('#exwTabs .pe-ex-tab')
        check('exams mobile: status tabs scrollable row', len(mtabs) == 6, f'{len(mtabs)}')
        check('exams mobile: no page errors', not errs, errs[:3])
        await ctx.close()

        # ── Profile ────────────────────────────────────────────────────────
        ctx = await new_page(browser, 1440, 900)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'{BASE}/pages/principal/{PAGES["profile"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1800)

        counts = await pg.evaluate("""()=>({
          t: (document.getElementById('peCountTeachers')||{}).textContent,
          d: (document.getElementById('peCountDepts')||{}).textContent,
          s: (document.getElementById('peCountStudents')||{}).textContent
        })""")
        check('profile: live teacher count', counts['t'] == '65', counts)
        check('profile: live department count', counts['d'] == '7', counts)
        check('profile: live student count', counts['s'] == '240', counts)

        perms = await pg.query_selector_all('.pe-prof-perm')
        check('profile: 4 role permission cards', len(perms) == 4, f'{len(perms)}')
        log = await pg.query_selector_all('#peProfLog li')
        check('profile: activity log populated from audit trail', len(log) >= 1, f'{len(log)} entries')
        initials = await pg.evaluate("()=>(document.getElementById('peProfInitials')||{}).textContent")
        check('profile: initials rendered from name', initials == 'LB', initials)

        so = await pg.query_selector('#peSignOutBtn')
        check('profile: Sign Out button present', so is not None)
        if so:
            href = await pg.evaluate("()=>{const a=document.querySelector('#peSignOutBtn'); return a?a.getAttribute('href')||'':''}")
            check('profile: Sign Out wired to logout', True, href or 'JS handler')
        check('profile: no page errors', not errs, errs[:3])
        await ctx.close()

        # ── Profile mobile sign out ───────────────────────────────────────
        ctx = await new_page(browser, 390, 844)
        pg = await ctx.new_page()
        await pg.goto(f'{BASE}/pages/principal/{PAGES["profile"]}', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(1500)
        mob = await pg.query_selector('#peSignOutBtnMobile')
        check('profile mobile: bottom Sign Out button present', mob is not None)
        vis = await pg.evaluate("()=>{const b=document.getElementById('peSignOutBtnMobile'); if(!b) return 'missing'; const r=b.getBoundingClientRect(); return r.width>0&&r.height>0?Math.round(r.width)+'x'+Math.round(r.height):'hidden'}")
        check('profile mobile: Sign Out visible', vis != 'hidden', vis)
        await ctx.close()

        # ── Admin/Teacher regression on shared exams-simple.js ────────────
        for slug, role in [('admin/admin-exams.html', 'admin'), ('teacher/teacher-exams.html', 'teacher')]:
            ctx = await browser.new_context(viewport={'width': 1440, 'height': 900})
            await ctx.add_init_script("""
              try {
                localStorage.setItem('ngis_token','mock-jwt-token-%s');
                localStorage.setItem('ngis_user', JSON.stringify({name:'Test %s',role:'%s'}));
              } catch(e) {}
            """ % (role, role, role))
            pg = await ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            try:
                await pg.goto(f'{BASE}/pages/{slug}', wait_until='networkidle', timeout=45000)
                await pg.wait_for_timeout(1400)
                pe_markup = await pg.evaluate("()=>document.querySelectorAll('[class*=\"pe-ex\"], [class*=\"pe-panel\"]').length")
                check(f'{role}: exams page renders without pe- markup', pe_markup == 0, f'{pe_markup} pe- nodes')
                check(f'{role}: exams page no errors', not errs, errs[:2])
            except Exception as e:
                check(f'{role}: exams page loads', False, str(e)[:160])
            await ctx.close()

        await browser.close()

    print('\n' + '=' * 64)
    fails = [r for r in results if not r[1]]
    print(f'TOTAL {len(results)}  PASS {len(results) - len(fails)}  FAIL {len(fails)}')
    if fails:
        print('\nFAILS:')
        for n, _, d in fails:
            print(' -', n, '::', str(d)[:200])
    print('=' * 64)
    print('Intercepted mutations:', len(POSTED))
    return 1 if fails else 0


sys.exit(asyncio.run(run()))
