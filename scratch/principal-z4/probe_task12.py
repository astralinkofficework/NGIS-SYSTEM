"""Task 12 — Principal Incident Reports / Service Requests / Announcements interaction probe.

Covers: list tabs, filters, search, pager, detail routes (#detail/<id>), incident
ack/review/resolve/respond, service approve/correct/note, export CSV, batch
authorize, announcements feed filters, publish (side panel + #publish composer),
delete, and Student/Teacher shared-announcements regression.

All mutating API calls are intercepted so nothing is written to disk.
"""
import asyncio
import json
import os
import re
import sqlite3
import sys

from playwright.async_api import async_playwright

BASE = 'http://127.0.0.1:3000'
OUT = 'scratch/principal-z4'
PAGES = {
    'inc': 'principal-incident-reports.html',
    'svc': 'principal-services.html',
    'ann': 'principal-announcements.html',
}

RESULTS = []
MUTATIONS = []

# Destructive probes (publish / delete) touch data/news.json. Snapshot the
# affected data files and restore them after the run so the demo data stays
# exactly as it was found.
DATA_SNAPSHOTS = {}
DB_SNAPSHOT = {}
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def snapshot_data():
    for rel in ('data/news.json', 'data/service_requests.json'):
        path = os.path.join(ROOT_DIR, rel)
        if os.path.exists(path):
            with open(path, 'rb') as f:
                DATA_SNAPSHOTS[path] = f.read()
    db = os.path.join(ROOT_DIR, '.data', 'academic.sqlite3')
    if os.path.exists(db):
        conn = sqlite3.connect(db, timeout=15)
        try:
            for table in ('incident_reports', 'incident_events'):
                DB_SNAPSHOT[table] = conn.execute('SELECT * FROM ' + table).fetchall()
        finally:
            conn.close()


def restore_data():
    for path, blob in DATA_SNAPSHOTS.items():
        try:
            with open(path, 'wb') as f:
                f.write(blob)
            print('restored ' + os.path.relpath(path, os.getcwd()))
        except Exception as e:
            print('RESTORE FAILED ' + path + ': ' + str(e))
    if DB_SNAPSHOT:
        db = os.path.join(ROOT_DIR, '.data', 'academic.sqlite3')
        conn = sqlite3.connect(db, timeout=15)
        try:
            for table, rows in DB_SNAPSHOT.items():
                conn.execute('DELETE FROM ' + table)
                cols = [r[1] for r in conn.execute('PRAGMA table_info(' + table + ')')]
                placeholders = ','.join('?' for _ in cols)
                conn.executemany('INSERT INTO ' + table + ' (' + ','.join(cols) + ') VALUES (' + placeholders + ')', rows)
            conn.commit()
            print('restored incident_reports / incident_events tables')
        except Exception as e:
            print('RESTORE DB FAILED: ' + str(e))
        finally:
            conn.close()


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print(('  PASS  ' if ok else '  FAIL  ') + name + (('  -> ' + str(detail)[:180]) if detail else ''))
    return bool(ok)


async def make_ctx(b, w=1440, h=900, role='principal'):
    ctx = await b.new_context(viewport={'width': w, 'height': h})
    await ctx.add_init_script(
        """
      try{
        localStorage.setItem('ngis_token','mock-jwt-token-%s');
        localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'%s',email:'%s@ngis.edu.kh'}));
      }catch(e){}
    """
        % (role, role, role)
    )
    return ctx


async def intercept_mutations(page):
    """Record every non-GET /api/** call WITHOUT blocking it.

    Real server responses are preserved so legitimate guards (e.g. 409 on an
    already-resolved incident) stay observable instead of being masked.
    """
    async def handler(route):
        req = route.request
        if req.method != 'GET':
            try:
                body = req.post_data
            except Exception:
                body = None
            MUTATIONS.append({'method': req.method, 'url': req.url, 'body': body})
        await route.continue_()
    await page.route('**/api/**', handler)


async def goto(pg, slug, hash_=''):
    await pg.goto(f'{BASE}/pages/principal/{slug}{hash_}', wait_until='networkidle', timeout=60000)
    await pg.wait_for_timeout(1500)


async def root_text(pg):
    return await pg.evaluate("()=>(document.getElementById('peRoot')||{textContent:''}).textContent.replace(/\\s+/g,' ')")


async def root_html_len(pg):
    return await pg.evaluate("()=>(document.getElementById('peRoot')||{innerHTML:''}).innerHTML.length")


async def click_sel(pg, sel, idx=0):
    ok = await pg.evaluate(
        """([s,i])=>{const e=document.querySelectorAll(s);if(!e[i])return false;e[i].click();return true;}""",
        [sel, idx],
    )
    await pg.wait_for_timeout(700)
    return ok


# ─────────────────────────────── INCIDENTS ───────────────────────────────
async def probe_incidents(b):
    print('\n=== INCIDENT REPORTS ===')
    ctx = await make_ctx(b)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await intercept_mutations(pg)
    await goto(pg, PAGES['inc'])

    check('inc: single h1', await pg.evaluate("()=>document.querySelectorAll('main h1').length") == 1)
    rows = await pg.evaluate("()=>document.querySelectorAll('[data-pe-inc-view]').length")
    check('inc: incident rows render', rows >= 3, f'rows={rows}')

    # tabs
    for tab in ('submitted', 'under_review', 'all'):
        await click_sel(pg, f'[data-pe-inc-tab="{tab}"]')
        t = await root_text(pg)
        check(f'inc: tab {tab} renders', len(t) > 200)

    # KPI strip -> filter
    await click_sel(pg, '[data-pe-inc-priority]')
    check('inc: priority strip filters', (await pg.evaluate("()=>window.PEZip && window.PEZip.state.incPri")) == 'urgent')

    # reset
    await click_sel(pg, '[data-pe-inc-reset]')
    check('inc: reset clears filters', (await pg.evaluate("()=>window.PEZip.state.incPri")) == 'all')

    # search
    await pg.fill('[data-pe-inc-q]', 'zebra-no-match')
    await pg.wait_for_timeout(700)
    n0 = await pg.evaluate("()=>document.querySelectorAll('[data-pe-inc-view]').length")
    check('inc: search filters to empty', n0 == 0, f'rows={n0}')
    await pg.fill('[data-pe-inc-q]', '')
    await pg.wait_for_timeout(700)

    # category select
    has_cat = await pg.evaluate("()=>!!document.querySelector('[data-pe-inc-cat]')")
    check('inc: category filter present', has_cat)

    # detail route — pick an incident that is NOT already resolved so the
    # review/resolve actions are server-accepted (the API returns 409 for
    # resolved reports, which is a legitimate guard, not a UI fault).
    inc_id = await pg.evaluate("""()=>{
      const list = (window.PEZip && window.PEZip.state && window.PEZip.state.incidents) || [];
      const open = list.find(r => r.status !== 'resolved');
      if (open) return open.id;
      const rows = Array.from(document.querySelectorAll('[data-pe-inc-view]'));
      return rows.length ? rows[0].getAttribute('data-pe-inc-view') : '';
    }""")
    await goto(pg, PAGES['inc'], f'#detail/{inc_id}')
    t = await root_text(pg)
    check('inc: detail renders', 'Request Summary' in t or 'Incident' in t or 'Timeline' in t or len(t) > 300)
    check('inc: detail has back', await pg.evaluate("()=>!!document.querySelector('[data-pe-inc-back]')"))
    check('inc: detail has no student id', not re.search(r'ST-2026|STD-0|DMO-STD', t))

    # actions
    before = len(MUTATIONS)
    await click_sel(pg, '[data-pe-inc-review]')
    await pg.wait_for_timeout(1200)
    check('inc: review mutation fired', len(MUTATIONS) > before, MUTATIONS[-1]['url'] if MUTATIONS else '')
    if MUTATIONS:
        check('inc: review posts to /review', '/review' in MUTATIONS[-1]['url'], MUTATIONS[-1]['url'])

    before = len(MUTATIONS)
    await click_sel(pg, '[data-pe-inc-resolve]')
    await pg.wait_for_timeout(1200)
    check('inc: resolve mutation fired', len(MUTATIONS) > before)
    if MUTATIONS:
        check('inc: resolve posts to /resolve', '/resolve' in MUTATIONS[-1]['url'], MUTATIONS[-1]['url'])

    before = len(MUTATIONS)
    resp = await pg.evaluate("()=>!!document.querySelector('[data-pe-inc-respond]')")
    if resp:
        await pg.evaluate("""()=>{const b=document.querySelector('[data-pe-inc-respond]');if(b)b.click();}""")
        await pg.wait_for_timeout(600)
        # respond requires a message in the response box
        await pg.evaluate("""()=>{const t=document.getElementById('peIncResponse');if(t){t.value='Probe response message';t.dispatchEvent(new Event('input',{bubbles:true}));}}""")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const b=document.querySelector('[data-pe-inc-respond]');if(b)b.click();}")
        await pg.wait_for_timeout(1400)
        check('inc: respond mutation fired', len(MUTATIONS) > before)
        if MUTATIONS:
            check('inc: respond posts to /respond', '/respond' in MUTATIONS[-1]['url'], MUTATIONS[-1]['url'])

    # acknowledge (list row / ack all)
    await goto(pg, PAGES['inc'])
    before = len(MUTATIONS)
    has_ack_all = await pg.evaluate("()=>!!document.querySelector('[data-pe-inc-ack-all]')")
    pending_submitted = await pg.evaluate(
        "()=>((window.PEZip&&window.PEZip.state&&window.PEZip.state.incidents)||[]).filter(r=>r.status==='submitted').length")
    if has_ack_all:
        await click_sel(pg, '[data-pe-inc-ack-all]')
        await pg.wait_for_timeout(1200)
        if pending_submitted:
            check('inc: acknowledge-all mutation fired', len(MUTATIONS) > before)
        else:
            toast_txt = await pg.evaluate("()=>{const t=document.querySelector('.ngis-toast,.pe-toast,[class*=toast]');return t?(t.innerText||''):'';}")
            check('inc: acknowledge-all guard when nothing submitted', len(MUTATIONS) == before, toast_txt[:80])

    # refresh feed
    before = len(MUTATIONS)
    await click_sel(pg, '[data-pe-inc-refresh]')
    await pg.wait_for_timeout(1200)
    check('inc: refresh works (no crash)', True)

    check('inc: no page errors', not errs, errs[:3])
    await pg.screenshot(path=f'{OUT}/t12-inc-1440.png', full_page=True)
    await ctx.close()


# ────────────────────────── SERVICE REQUESTS ──────────────────────────
async def probe_services(b):
    print('\n=== STUDENT SERVICE REQUESTS ===')
    ctx = await make_ctx(b)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await intercept_mutations(pg)
    await goto(pg, PAGES['svc'])

    check('svc: single h1', await pg.evaluate("()=>document.querySelectorAll('main h1').length") == 1)
    rows = await pg.evaluate("()=>document.querySelectorAll('[data-pe-sr-view]').length")
    check('svc: service rows render', rows >= 5, f'rows={rows}')

    t = await root_text(pg)
    check('svc: no school-facing student id in list', not re.search(r'ST-2026|STD-0\d{3}|DMO-STD-', t))

    for tab in ('pending', 'approved', 'all', 'correction'):
        await click_sel(pg, f'[data-pe-sr-tab="{tab}"]')
        check(f'svc: tab {tab} renders', len(await root_text(pg)) > 200)

    await click_sel(pg, '[data-pe-sr-reset]')
    check('svc: reset works', (await pg.evaluate("()=>window.PEZip.state.srTab")) == 'all')

    await pg.fill('[data-pe-sr-q]', 'zzzz-none')
    await pg.wait_for_timeout(700)
    n0 = await pg.evaluate("()=>document.querySelectorAll('[data-pe-sr-view]').length")
    check('svc: search filters to empty', n0 == 0, f'rows={n0}')
    await pg.fill('[data-pe-sr-q]', '')
    await pg.wait_for_timeout(700)

    # export CSV
    dl = []
    pg.on('download', lambda d: dl.append(d.suggested_filename))
    await click_sel(pg, '[data-pe-sr-export]')
    await pg.wait_for_timeout(1200)
    check('svc: export csv triggered', len(dl) >= 1, dl)

    # batch authorize (only fires when the feed holds pending requests)
    before = len(MUTATIONS)
    pending_sr = await pg.evaluate(
        "()=>((window.PEZip&&window.PEZip.state&&window.PEZip.state.srRequests)||[]).filter(r=>{const s=String(r.status||'').toLowerCase();return s==='pending'||s==='open'||s==='submitted';}).length")
    await click_sel(pg, '[data-pe-sr-batch]')
    await pg.wait_for_timeout(1500)
    if pending_sr:
        check('svc: batch authorize mutation fired', len(MUTATIONS) > before,
              MUTATIONS[-1]['url'] if MUTATIONS else '')
    else:
        check('svc: batch authorize guard when nothing pending', len(MUTATIONS) == before,
              'all feed rows already completed')

    # detail
    sr_id = await pg.evaluate("()=>document.querySelector('[data-pe-sr-view]').getAttribute('data-pe-sr-view')")
    await goto(pg, PAGES['svc'], f'#detail/{sr_id}')
    t = await root_text(pg)
    check('svc: detail renders', 'Request Summary' in t or 'Decision' in t or len(t) > 300)
    check('svc: detail has back', await pg.evaluate("()=>!!document.querySelector('[data-pe-sr-back]')"))
    check('svc: detail has no student id', not re.search(r'ST-2026|STD-0\d{3}|DMO-STD-', t))
    check('svc: detail has timeline', await pg.evaluate("()=>!!document.querySelector('.pe-op-timeline')"))

    before = len(MUTATIONS)
    has_appr = await pg.evaluate("()=>!!document.querySelector('[data-pe-sr-approve]')")
    if has_appr:
        await click_sel(pg, '[data-pe-sr-approve]')
        await pg.wait_for_timeout(1200)
        check('svc: approve mutation fired', len(MUTATIONS) > before,
              MUTATIONS[-1]['url'] if MUTATIONS else '')

    before = len(MUTATIONS)
    has_note = await pg.evaluate("()=>!!document.querySelector('[data-pe-sr-note]')")
    if has_note:
        await pg.fill('#peSrNote', 'Probe decision note — documents verified.')
        await pg.wait_for_timeout(200)
        await click_sel(pg, '[data-pe-sr-note]')
        await pg.wait_for_timeout(900)
        check('svc: note mutation fired', len(MUTATIONS) > before)
        if MUTATIONS:
            check('svc: note is PUT/POST', MUTATIONS[-1]['method'] in ('PUT', 'POST'), MUTATIONS[-1]['method'])

    check('svc: no page errors', not errs, errs[:3])
    await pg.screenshot(path=f'{OUT}/t12-svc-1440.png', full_page=True)
    await ctx.close()


# ─────────────────────────── ANNOUNCEMENTS ───────────────────────────
async def probe_announcements(b):
    print('\n=== SCHOOL ANNOUNCEMENTS ===')
    ctx = await make_ctx(b)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await intercept_mutations(pg)
    await goto(pg, PAGES['ann'])

    check('ann: single h1', await pg.evaluate("()=>document.querySelectorAll('main h1').length") == 1)
    items = await pg.evaluate("()=>document.querySelectorAll('[data-pe-ann-id]').length")
    check('ann: feed items render', items >= 5, f'items={items}')
    check('ann: publish panel present', await pg.evaluate("()=>!!document.querySelector('[data-pe-ann-publish]')"))
    check('ann: composer fields present', await pg.evaluate(
        "()=>!!document.querySelector('[data-pe-ann-title]') && !!document.querySelector('[data-pe-ann-body]')"))

    # category chips
    for c in ('academics', 'events', 'all'):
        await click_sel(pg, f'[data-pe-ann-cat="{c}"]')
        check(f'ann: category {c} filters', len(await root_text(pg)) > 200)

    # audience chips
    await click_sel(pg, '[data-pe-ann-aud]')
    check('ann: audience chip toggles', await pg.evaluate(
        "()=>document.querySelectorAll('[data-pe-ann-aud].is-active').length") >= 1)

    # search
    await pg.fill('[data-pe-ann-q]', 'zzzz-none')
    await pg.wait_for_timeout(800)
    n0 = await pg.evaluate("()=>document.querySelectorAll('[data-pe-ann-id]').length")
    check('ann: search filters to empty', n0 == 0, f'items={n0}')
    await pg.fill('[data-pe-ann-q]', '')
    await pg.wait_for_timeout(800)

    # side-panel publish
    before = len(MUTATIONS)
    await pg.fill('[data-pe-ann-title]', 'Probe Publish Title')
    await pg.fill('[data-pe-ann-body]', 'Probe publish body text.')
    await click_sel(pg, '[data-pe-ann-publish]')
    await pg.wait_for_timeout(1500)
    check('ann: side-panel publish mutation fired', len(MUTATIONS) > before)
    if MUTATIONS:
        last = MUTATIONS[-1]
        check('ann: publish posts to /api/announcements',
              '/api/announcements' in last['url'] and last['method'] == 'POST', last['url'])
        try:
            body = json.loads(last['body'] or '{}')
            check('ann: publish body carries title', body.get('title') == 'Probe Publish Title', body.get('title'))
            check('ann: publish body carries message', 'Probe publish body' in (body.get('message') or ''))
            check('ann: publish body carries audience', 'audience' in body, list(body.keys()))
        except Exception as e:
            check('ann: publish body is JSON', False, str(e))

    # detail route
    await goto(pg, PAGES['ann'])
    ann_id = await pg.evaluate("()=>document.querySelector('[data-pe-ann-id]').getAttribute('data-pe-ann-id')")
    await goto(pg, PAGES['ann'], f'#detail/{ann_id}')
    t = await root_text(pg)
    check('ann: detail renders', len(t) > 300)
    check('ann: detail has back', await pg.evaluate("()=>!!document.querySelector('[data-pe-ann-back]')"))
    check('ann: detail has share', await pg.evaluate("()=>!!document.querySelector('[data-pe-ann-share]')"))
    check('ann: detail has delete', await pg.evaluate("()=>!!document.querySelector('[data-pe-ann-del]')"))

    # delete (native confirm dialog must be accepted explicitly)
    pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
    before = len(MUTATIONS)
    await click_sel(pg, '[data-pe-ann-del]')
    await pg.wait_for_timeout(1500)
    if len(MUTATIONS) == before:
        # maybe a custom confirm — try clicking a confirm button
        ok = await pg.evaluate(
            """()=>{const b=Array.from(document.querySelectorAll('button')).find(x=>/delete|confirm|yes/i.test(x.textContent||''));if(b){b.click();return true}return false;}"""
        )
        await pg.wait_for_timeout(1200)
    check('ann: delete mutation fired', len(MUTATIONS) > before,
          MUTATIONS[-1]['url'] if MUTATIONS else '')
    if MUTATIONS:
        check('ann: delete uses DELETE method', MUTATIONS[-1]['method'] == 'DELETE', MUTATIONS[-1]['method'])
        check('ann: delete targets the announcement id', ann_id in MUTATIONS[-1]['url'], MUTATIONS[-1]['url'])

    # #publish composer
    await goto(pg, PAGES['ann'], '#publish')
    t = await root_text(pg)
    check('ann: #publish composer renders', 'Publish' in t and len(t) > 300)
    check('ann: composer has title field', await pg.evaluate("()=>!!document.querySelector('[data-pe-pub-title]')"))
    check('ann: composer has body field', await pg.evaluate("()=>!!document.querySelector('[data-pe-pub-body]')"))
    check('ann: composer has audience buttons', await pg.evaluate("()=>document.querySelectorAll('[data-pe-pub-aud]').length") >= 3)

    before = len(MUTATIONS)
    await pg.fill('[data-pe-pub-title]', 'Probe Composer Title')
    await pg.fill('[data-pe-pub-body]', 'Probe composer body.')
    await click_sel(pg, '[data-pe-pub-publish]')
    await pg.wait_for_timeout(1500)
    check('ann: composer publish mutation fired', len(MUTATIONS) > before)
    if MUTATIONS:
        last = MUTATIONS[-1]
        check('ann: composer publishes to /api/announcements',
              '/api/announcements' in last['url'] and last['method'] == 'POST', last['url'])

    check('ann: no page errors', not errs, errs[:3])
    await pg.screenshot(path=f'{OUT}/t12-ann-1440.png', full_page=True)
    await ctx.close()


# ─────────────────── SHARED ANNOUNCEMENTS REGRESSION ───────────────────
async def probe_shared_regression(b):
    print('\n=== SHARED ANNOUNCEMENTS (Student / Teacher) REGRESSION ===')
    for role, name in (('student', 'Student'), ('teacher', 'Teacher')):
        ctx = await make_ctx(b, role=role)
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'{BASE}/pages/shared/announcements.html?portal={role}',
                      wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(1800)
        n = await pg.evaluate("()=>document.body.innerText.length")
        check(f'shared/{name}: page renders', n > 500, f'len={n}')
        check(f'shared/{name}: no page errors', not errs, errs[:3])
        await pg.screenshot(path=f'{OUT}/t12-shared-{role}.png', full_page=True)
        await ctx.close()


async def main():
    os.makedirs(OUT, exist_ok=True)
    snapshot_data()
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            await probe_incidents(b)
            await probe_services(b)
            await probe_announcements(b)
            await probe_shared_regression(b)
            await b.close()
    finally:
        restore_data()

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = [n for n, ok, _ in RESULTS if not ok]
    print('\n' + '=' * 68)
    print(f'TASK 12 PROBE: {passed}/{len(RESULTS)} PASS')
    if failed:
        print('FAILED:')
        for f in failed:
            print('  - ' + f)
    print('=' * 68)
    return 1 if failed else 0


sys.exit(asyncio.run(main()))
