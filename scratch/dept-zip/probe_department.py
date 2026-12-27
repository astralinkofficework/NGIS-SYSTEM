"""Department Hub ZIP redesign — visual + interaction probe.

Captures 1440 / 1024 / 768 / 390 / 320 screenshots and checks overflow,
single h1, JS errors, ZIP section visibility, dynamic badges, search filter,
and link routing for /department.html?id=english&portal=student.
"""
import asyncio
import os
from playwright.async_api import async_playwright

BASE = 'http://127.0.0.1:3000'
OUT = 'scratch/dept-zip'
URL = BASE + '/pages/shared/department.html?id=english&portal=student'
VIEWS = [('1440', 1440, 900), ('1024', 1024, 768), ('768', 768, 1024), ('390', 390, 844), ('320', 320, 720)]

RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  PASS  ' if ok else '  FAIL  ') + name + (('  -> ' + str(detail)[:160]) if detail else ''))


async def make_page(b, w, h):
    ctx = await b.new_context(viewport={'width': w, 'height': h})
    await ctx.add_init_script(
        "try{localStorage.setItem('ngis_token','mock-jwt-token-student');"
        "localStorage.setItem('ngis_user', JSON.stringify({name:'Nrinphouneta Hok',role:'student'}));}catch(e){}"
    )
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    return ctx, pg, errs


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for tag, w, h in VIEWS:
            ctx, pg, errs = await make_page(b, w, h)
            await pg.goto(URL, wait_until='networkidle', timeout=60000)
            await pg.wait_for_timeout(1400)
            info = await pg.evaluate("""() => {
              const vis = e => { if(!e) return false; const r=e.getBoundingClientRect(); const s=getComputedStyle(e);
                return r.width>0 && r.height>0 && s.display!=='none' && s.visibility!=='hidden'; };
              const h1 = document.querySelector('main h1');
              const desk = document.querySelector('.dz-desk');
              const mob = document.querySelector('.dz-mob');
              return {
                h1: h1 ? h1.textContent.trim() : null,
                h1Count: document.querySelectorAll('main h1').length,
                h1Font: h1 ? getComputedStyle(h1).fontFamily : '',
                h1Size: h1 ? getComputedStyle(h1).fontSize : '',
                h1Weight: h1 ? getComputedStyle(h1).fontWeight : '',
                ov: document.documentElement.scrollWidth - innerWidth,
                bodyBg: getComputedStyle(document.body).backgroundColor,
                desk: vis(desk), mob: vis(mob),
                deskCards: document.querySelectorAll('.dz-desk .dz-quick').length,
                mobCards: document.querySelectorAll('.dz-mob .dz-m-quick').length,
                weekDesk: document.querySelectorAll('#dzWeekDesk .dz-day').length,
                weekMob: document.querySelectorAll('#dzWeekMob .dz-m-day').length,
                heroBg: (() => { const e=document.querySelector('.hero:has(.hero-body), .hero.hero-subpage-strip'); return e?getComputedStyle(e).backgroundColor:null; })(),
                heroBody: !!document.querySelector('.hero-body'),
                searchH: document.querySelector('#hub-search') ? document.querySelector('#hub-search').getBoundingClientRect().height : 0,
              };
            }""")
            check(f'{tag}: single h1', info['h1Count'] == 1, info['h1Count'])
            check(f'{tag}: h1 title', info['h1'] == 'English Department Hub', info['h1'])
            check(f'{tag}: h1 Jakarta', 'Plus Jakarta Sans' in info['h1Font'], info['h1Font'])
            check(f'{tag}: no overflow', info['ov'] <= 1, f"ov={info['ov']}")
            check(f'{tag}: canvas #F7F9F7', info['bodyBg'] == 'rgb(247, 249, 247)', info['bodyBg'])
            if w >= 768:
                check(f'{tag}: desktop layout visible', info['desk'] and not info['mob'], f"desk={info['desk']} mob={info['mob']}")
                check(f'{tag}: 4 quick cards', info['deskCards'] == 4, info['deskCards'])
                check(f'{tag}: 5 schedule days', info['weekDesk'] == 5, info['weekDesk'])
            else:
                check(f'{tag}: mobile layout visible', info['mob'] and not info['desk'], f"mob={info['mob']} desk={info['desk']}")
                check(f'{tag}: 4 mobile quick cards', info['mobCards'] == 4, info['mobCards'])
                check(f'{tag}: 5 mobile schedule days', info['weekMob'] == 5, info['weekMob'])
            check(f'{tag}: search 44px', abs(info['searchH'] - 44) <= 1, info['searchH'])
            if w <= 430:
                check(f'{tag}: no green hero', info['heroBg'] in (None, 'rgba(0, 0, 0, 0)', 'transparent') and not info['heroBody'], f"bg={info['heroBg']} body={info['heroBody']}")
            check(f'{tag}: no page errors', not errs, errs[:2])
            await pg.screenshot(path=f'{OUT}/dept_{tag}.png', full_page=True)
            await ctx.close()

        # interactions (desktop)
        ctx, pg, errs = await make_page(b, 1440, 900)
        await pg.goto(URL, wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(1200)
        links = await pg.evaluate("""() => {
          const out = {};
          document.querySelectorAll('.dz-desk [data-mod]').forEach(el => out[el.dataset.mod] = el.getAttribute('href'));
          return out;
        }""")
        check('links: tasks -> assignments', 'student-assignments.html?dept=english' in links.get('tasks', ''), links.get('tasks'))
        check('links: reports -> grades', 'student-grades.html?dept=english' in links.get('reports', ''), links.get('reports'))
        check('links: exams -> exams', 'student-exams.html?dept=english' in links.get('exams', ''), links.get('exams'))
        check('links: timetable -> timetable', 'student-timetable.html?dept=english' in links.get('timetable', ''), links.get('timetable'))
        check('links: announcements', 'announcements.html?dept=english&portal=student' in links.get('announcements', ''), links.get('announcements'))
        check('links: lessons', 'lessons.html?dept=english&portal=student' in links.get('lessons', ''), links.get('lessons'))

        badges = await pg.evaluate("""() => {
          const g = k => (document.querySelector('.dz-desk [data-badge="' + k + '"]') || {}).textContent;
          return { reports: g('reports'), lessons: g('lessons'), tasks: g('tasks'), exams: g('exams'), timetable: g('timetable') };
        }""")
        check('badges: reports', badges['reports'] == '4 Reports', badges['reports'])
        check('badges: lessons', badges['lessons'] == '48 Files', badges['lessons'])
        check('badges: timetable', badges['timetable'] == 'Mon – Thu', badges['timetable'])

        await pg.fill('#hub-search', 'exam')
        await pg.wait_for_timeout(300)
        vis = await pg.evaluate("() => [...document.querySelectorAll('.dz-desk [data-hub-item]')].filter(e => !e.hidden).map(e => e.dataset.mod)")
        check('search: filters to exams', vis == ['exams'], vis)
        clear_hidden = await pg.evaluate("() => document.getElementById('hub-search-clear').hidden")
        check('search: clear button visible', clear_hidden is False, clear_hidden)
        await pg.click('#hub-search-clear')
        await pg.wait_for_timeout(300)
        vis2 = await pg.evaluate("() => [...document.querySelectorAll('.dz-desk [data-hub-item]')].filter(e => !e.hidden).length")
        check('search: clear restores all', vis2 == 6, vis2)
        await pg.fill('#hub-search', 'zzzz-none')
        await pg.wait_for_timeout(300)
        empty = await pg.evaluate("() => document.querySelector('.dz-desk [data-dz-empty]').classList.contains('is-visible')")
        check('search: empty state visible', empty)
        await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(300)
        vis3 = await pg.evaluate("() => [...document.querySelectorAll('.dz-desk [data-hub-item]')].filter(e => !e.hidden).length")
        check('search: Escape clears', vis3 == 6, vis3)

        # khmer dept parity with ZIP example
        await pg.goto(BASE + '/pages/shared/department.html?id=khmer&portal=student', wait_until='networkidle')
        await pg.wait_for_timeout(1000)
        k = await pg.evaluate("""() => ({
          h1: document.querySelector('main h1').textContent.trim(),
          dayCount: document.querySelectorAll('#dzWeekDesk .dz-day--has').length,
          emptyCount: document.querySelectorAll('#dzWeekDesk .dz-day:not(.dz-day--has)').length,
          titles: [...document.querySelectorAll('#dzWeekDesk .dz-day-title')].map(e => e.textContent.trim()),
          rooms: [...document.querySelectorAll('#dzWeekDesk .dz-day-room')].map(e => e.textContent.trim())
        })""")
        check('khmer: h1', k['h1'] == 'Khmer Department Hub', k['h1'])
        check('khmer: 3 class days / 2 empty', k['dayCount'] == 3 and k['emptyCount'] == 2, k)
        check('khmer: ZIP titles', k['titles'] == ['Khmer Literature', 'Grammar & Composition', 'Reading & Analysis'], k['titles'])
        check('khmer: Room 105', all(r == 'Room 105' for r in k['rooms']), k['rooms'])
        await pg.screenshot(path=f'{OUT}/dept_khmer_1440.png', full_page=True)
        await pg.wait_for_timeout(200)
        await ctx.close()
        await b.close()

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print('\n' + '=' * 60)
    print(f'DEPT ZIP PROBE: {passed}/{len(RESULTS)} PASS')
    fails = [n for n, ok, _ in RESULTS if not ok]
    if fails:
        print('FAILED:')
        for f in fails:
            print(' -', f)


asyncio.run(main())
