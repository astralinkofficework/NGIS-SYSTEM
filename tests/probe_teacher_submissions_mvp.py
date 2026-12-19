"""
Probe: Responsive Master-Detail Layout (teacher-submissions.html)
Verifies AGENTS.md Teacher Portal Rule 12: on-demand evaluation drawer,
desktop 65/35 split >=1024px, full-screen slide-in panel <1024px (never
stacked), scroll-lock + dock hiding, compact mobile rows, publish flow.
"""
import sys, json, base64
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:3000/pages/teacher/teacher-submissions.html"
results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("  — " + str(detail) if detail else ""))

def mock(route):
    req = route.request; url = req.url
    if req.method == "POST" and "/grade/pending" in url:
        route.fulfill(status=200, content_type="application/json",
                      body=json.dumps({"success": True, "data": {"opId": "op-1"}}))
    elif "/grade/" in url and req.method == "POST":
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"success": True}))
    else:
        route.continue_()

def widths(page):
    return page.evaluate("""() => {
        const t = document.getElementById('submissionsTableCard').getBoundingClientRect();
        const d = document.getElementById('scoringDrawer');
        const dr = d.classList.contains('hidden') ? null : d.getBoundingClientRect();
        return { table: Math.round(t.width), drawer: dr ? Math.round(dr.width) : null,
                 total: Math.round(t.width + (dr ? dr.width : 0)) };
    }""")

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── DESKTOP 1440 ──
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.route("**/api/**", mock)
        pg = ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until="networkidle"); pg.wait_for_timeout(800)

        hidden = pg.evaluate("document.getElementById('scoringDrawer').classList.contains('hidden')")
        check("desktop: drawer hidden on load (no reserved column)", hidden)
        w = widths(pg)
        check("desktop: table full width when nothing selected", w["drawer"] is None, w)

        # No default selection: neutral drawer state
        neutral = pg.evaluate("document.getElementById('drawerStudentName').textContent")
        check("desktop: no auto-selected student", "No student selected" in neutral or hidden, neutral)

        # Select first row → drawer opens, ~65/35
        first_id = pg.evaluate("document.querySelector('#submissionsTableBody tr[data-student-id]').dataset.studentId")
        pg.evaluate(f"window.selectStudent('{first_id}')"); pg.wait_for_timeout(400)
        w = widths(pg)
        ratio = w["drawer"] / (w["table"] + w["drawer"])
        check("desktop: drawer opens on selection", w["drawer"] is not None, w)
        check("desktop: ~65/35 split", 0.22 <= ratio <= 0.42, f"drawer share {ratio:.2f}")

        # re-click same row toggles closed
        pg.evaluate(f"""() => window.onRowClick({{ target: {{ tagName: 'DIV', closest: () => null }} }}, '{first_id}')""")
        pg.wait_for_timeout(400)
        w2 = widths(pg)
        check("desktop: re-click closes drawer (full width restored)", w2["drawer"] is None, w2)

        # publish flow: select, set score, publish
        pg.evaluate(f"window.selectStudent('{first_id}')"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('drawerScoreInput').value = '92'")
        pg.evaluate("window.saveAndPublishMark()"); pg.wait_for_timeout(900)
        # Graded rows leave the To Review queue (default tab) — verify via All tab.
        # Final mark = score 92 − 5 late penalty = 87.
        pg.evaluate("window.onTabChange('all')"); pg.wait_for_timeout(300)
        graded = pg.evaluate(f"""() => {{
            const s = document.querySelector('#submissionsTableBody tr[data-student-id="{first_id}"]');
            return s ? s.textContent.includes('Graded') && s.textContent.includes('87') : false;
        }}""")
        undo_present = pg.evaluate("!!document.querySelector('.ngis-undo-toast')")
        check("desktop: publish flow updates row + undo toast", graded and undo_present)

        # review icon opens drawer
        pg.evaluate("window.closeEvaluationDrawer()"); pg.wait_for_timeout(300)
        rev = pg.evaluate("""() => {
            const b=[...document.querySelectorAll('#submissionsTableBody .action-icon-btn')]
              .find(x=>(x.getAttribute('aria-label')||'').startsWith('Review Submission'));
            if (!b) return false; b.click(); return true;
        }""")
        pg.wait_for_timeout(400)
        check("desktop: review icon opens evaluation panel", rev and not pg.evaluate("document.getElementById('scoringDrawer').classList.contains('hidden')"))
        pg.evaluate("window.closeEvaluationDrawer()"); pg.wait_for_timeout(300)
        check("desktop: no JS errors", not errs, errs[:2])
        ctx.close()

        # ── TABLET 768 ──
        tctx = browser.new_context(viewport={"width": 768, "height": 1024})
        tctx.route("**/api/**", mock)
        tp = tctx.new_page()
        terrs = []; tp.on("pageerror", lambda e: terrs.append(str(e)))
        tp.goto(URL, wait_until="networkidle"); tp.wait_for_timeout(800)
        overflow = tp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("tablet: no horizontal overflow", overflow <= 1, f"{overflow}px")
        stacked = tp.evaluate("""() => {
            const t = document.getElementById('submissionsTableCard').getBoundingClientRect();
            const d = document.getElementById('scoringDrawer');
            return !d.classList.contains('hidden') && d.getBoundingClientRect().top > t.bottom;
        }""")
        check("tablet: drawer never stacked under table (hidden by default)", not stacked)
        tp.evaluate(f"window.selectStudent('{first_id}')"); tp.wait_for_timeout(400)
        fixed_panel = tp.evaluate("""() => {
            const d = document.getElementById('scoringDrawer');
            const s = getComputedStyle(d);
            return s.position === 'fixed' && Math.round(d.getBoundingClientRect().width) === 768;
        }""")
        navs_hidden = tp.evaluate("""() => ['mobBottomNav','ngisChipDock'].every(id => {
            const n = document.getElementById(id); return !n || getComputedStyle(n).display === 'none';
        })""")
        locked = tp.evaluate("document.body.classList.contains('tp-panel-open') && getComputedStyle(document.body).overflow === 'hidden'")
        check("tablet: full-screen evaluation panel", fixed_panel)
        check("tablet: bottom navs hidden + scroll locked", navs_hidden and locked)
        footer = tp.evaluate("""() => {
            const btns = [...document.querySelectorAll('#scoringDrawer .drawer-footer button')];
            const last = btns[btns.length-1].getBoundingClientRect();
            return last.bottom <= window.innerHeight + 1;
        }""")
        check("tablet: action footer reachable", footer)
        # scroll restore
        tp.evaluate("window.closeEvaluationDrawer()"); tp.wait_for_timeout(400)
        unlocked = tp.evaluate("!document.body.classList.contains('tp-panel-open')")
        navs_back = tp.evaluate("""() => ['mobBottomNav','ngisChipDock'].some(id => {
            const n = document.getElementById(id); return n && getComputedStyle(n).display !== 'none';
        })""")
        check("tablet: unlock + navs restored on close", unlocked and navs_back)
        check("tablet: no JS errors", not terrs, terrs[:2])
        tctx.close()

        # ── MOBILE 390 + 320 ──
        for width in (390, 320):
            mctx = browser.new_context(viewport={"width": width, "height": 844}, is_mobile=True, has_touch=True)
            mctx.route("**/api/**", mock)
            mp = mctx.new_page()
            merrs = []; mp.on("pageerror", lambda e: merrs.append(str(e)))
            mp.goto(URL, wait_until="networkidle"); mp.wait_for_timeout(800)
            ov = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"mobile {width}: no horizontal overflow", ov <= 1, f"{ov}px")
            hidden_cols = mp.evaluate("""() => {
                const ths=[...document.querySelectorAll('#submissionsTable thead th')];
                const hidden=ths.filter(th=>getComputedStyle(th).display==='none').length;
                const vis=ths.filter(th=>getComputedStyle(th).display!=='none').map(th=>th.textContent.trim());
                return {hidden, vis};
            }""")
            # Canonical submissions table is 6 columns; at mobile it compacts
            # rather than dropping the essential Student / Status / Action set.
            check(f"mobile {width}: essential columns visible (list rows)",
                  all(c in hidden_cols["vis"] for c in ("Student", "Status", "Action")), hidden_cols["vis"])
            one_line = mp.evaluate("""() => {
                const id=document.querySelector('#submissionsTableBody td .font-mono');
                if (!id) return true;
                return id.getBoundingClientRect().height < 20;
            }""")
            check(f"mobile {width}: student ID on one line", one_line)
            # open panel via review icon
            opened = mp.evaluate("""() => {
                const b=[...document.querySelectorAll('#submissionsTableBody .action-icon-btn')]
                  .find(x=>/Review Submission|Preview Submission/.test(x.getAttribute('aria-label')||''));
                if (!b) return false; b.click(); return true;
            }""")
            mp.wait_for_timeout(500)
            full = mp.evaluate("""() => {
                const d=document.getElementById('scoringDrawer');
                if (d.classList.contains('hidden')) return false;
                const r=d.getBoundingClientRect();
                return getComputedStyle(d).position==='fixed' && Math.round(r.width)==={w} && Math.round(r.height)===844;
            }""".replace("{w}", str(width)))
            navs = mp.evaluate("""() => ['mobBottomNav','ngisChipDock'].every(id => {
                const n=document.getElementById(id); return !n || getComputedStyle(n).display==='none';
            })""")
            back_visible = mp.evaluate("getComputedStyle(document.querySelector('#scoringDrawer .drawer-back-btn')).display !== 'none'")
            scrollable = mp.evaluate("""() => {
                const c=document.getElementById('drawerContent');
                return getComputedStyle(c).overflowY==='auto';
            }""")
            check(f"mobile {width}: review opens full-screen panel", opened and full)
            check(f"mobile {width}: navs hidden, Back visible, content scrolls", navs and back_visible and scrollable)
            mp.evaluate("window.closeEvaluationDrawer()"); mp.wait_for_timeout(400)
            back = mp.evaluate("!document.body.classList.contains('tp-panel-open')")
            check(f"mobile {width}: state restored on close", back)
            check(f"mobile {width}: no JS errors", not merrs, merrs[:2])
            mctx.close()

        # ── WIDE 1920 sanity ──
        wctx = browser.new_context(viewport={"width": 1920, "height": 1000})
        wctx.route("**/api/**", mock)
        wp = wctx.new_page()
        wp.goto(URL, wait_until="networkidle"); wp.wait_for_timeout(600)
        wp.evaluate(f"window.selectStudent('{first_id}')"); wp.wait_for_timeout(400)
        w3 = widths(wp)
        check("1920: split holds", w3["drawer"] is not None and w3["table"] > w3["drawer"], w3)
        wctx.close()
        browser.close()

    fails = [r for r in results if not r[1]]
    print(f"\n{len(results)-len(fails)}/{len(results)} passed")
    if fails: sys.exit(1)

run()
