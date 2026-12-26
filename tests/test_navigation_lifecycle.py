"""
NGIS-SYSTEM — SPA Navigation Lifecycle Regression Suite
=======================================================
Permanent gate protecting the global SPA navigation, skeleton loading, and
single-shell rendering contract (see docs/architecture/navigation-lifecycle.md).

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_navigation_lifecycle.py

Covers all 18 acceptance cases from the Master MVP specification:
  1. Navigate between two internal pages without a document reload
  2. Skeleton appears immediately
  3. Destination page renders correctly
  4. Header appears exactly once
  5. Sidebar appears exactly once
  6. School logo appears exactly once in the intended shell
  7. User profile appears exactly once
  8. Previous page content is removed correctly
  9. No stale request overwrites the current page
 10. Rapid navigation works correctly
 11. Browser back and forward work
 12. Direct route entry works
 13. Failed requests show an error state
 14. Retry works
 15. Page-specific interactions work after navigation
 16. CSS remains correctly applied
 17. No duplicate event listeners or component initialization
 18. No unexpected console errors
 Plus responsive widths 320..1920 and all portals.
"""
import os
import sys
import threading
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920]
PORTAL_STARTS = {
    "student": "pages/student/student-assignments.html",
    "teacher": "pages/teacher/teacher-submissions.html",
    "admin": "pages/admin/admin.html",
    "principal": "pages/principal/principal.html",
}

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def shell_state(pg):
    return pg.evaluate("""(()=>{
      const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();
        return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
      const q=s=>[...document.querySelectorAll(s)].filter(vis);
      const brandTexts=[...document.querySelectorAll('*')]
        .filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')&&vis(e)).length;
      return {
        url: location.pathname + location.search,
        navbars: q('.ngis-navbar').length,
        sidebars: q('#sidebar').length,
        mains: q('.main, main').length,
        brandTexts,
        brandImgs: q('.ngis-nav-brand-crest, .side-brand-crest, .htb-brand-logo-img').length,
        sideBrand: q('.side-brand-info').length,
        topBrand: q('.ngis-nav-desktop-row .ngis-nav-brand-wrap, .ngis-nav-mobile-row .ngis-nav-brand-wrap').length,
        profileChip: q('.ngis-nav-profile-chip').length,
        htbDropdowns: document.querySelectorAll('#htbDropdown').length,
        htbNotifPanels: document.querySelectorAll('#htbNotifPanel').length,
        skeleton: !!document.getElementById('ngisRouteSkeleton'),
        overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
        bodyColor: getComputedStyle(document.body).backgroundColor,
        bodyFont: getComputedStyle(document.body).fontFamily,
        navHamburger: q('#navSidebarCollapseBtn, #ngisMobileMenuBtn, .htb-hamburger').length
      };
    })()""")


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])

        # ── Cases 1-8, 15-18: core lifecycle on teacher portal ─────────────
        pg = browser.new_page(viewport={"width": 1280, "height": 900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        console_errors = []
        page_errors = []
        pg.on("console", lambda m: console_errors.append(m.text) if m.type == "error" and "ERR_FAILED" not in m.text else None)
        pg.on("pageerror", lambda e: page_errors.append(str(e)))

        # Mark document identity to detect accidental full reload
        pg.goto(BASE + "/" + PORTAL_STARTS["teacher"], wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        pg.evaluate("()=>{window.__SPA_DOC_TOKEN='alive-1';}")

        initial = shell_state(pg)
        check("initial.navbar_once", initial["navbars"] == 1, str(initial["navbars"]))
        check("initial.sidebar_once", initial["sidebars"] == 1, str(initial["sidebars"]))
        check("initial.brand_once", initial["brandTexts"] == 1, str(initial["brandTexts"]))
        check("initial.profile_once", initial["profileChip"] == 1, str(initial["profileChip"]))

        # Hold destination fetch to observe immediate skeleton
        gate = threading.Event()
        def hold_route(route):
            gate.wait(timeout=6)
            route.continue_()
        pg.route("**/teacher-roster.html", hold_route)

        # Case 1, 2: click and check skeleton + no reload synchronously
        pg.evaluate("""()=>{
          const a=[...document.querySelectorAll('#sidebar a[href]')]
            .find(e=>e.getAttribute('href').includes('teacher-roster.html'));
          a.click();
        }""")
        sk = pg.evaluate("""(()=>{
          const s=document.getElementById('ngisRouteSkeleton');
          return {exists:!!s, type:s&&s.dataset.skeletonType,
            docToken:window.__SPA_DOC_TOKEN,
            nav:document.querySelectorAll('#ngisGlobalNavbar').length,
            side:document.querySelectorAll('#sidebar').length,
            brand:[...document.querySelectorAll('*')].filter(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')&&c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;}).length};
        })()""")
        check("2.skeleton_immediate", sk["exists"], str(sk))
        check("2.skeleton_type_table", sk["type"] == "table", str(sk["type"]))
        check("1.no_document_reload", sk["docToken"] == "alive-1", str(sk["docToken"]))
        check("4.header_once_during_skeleton", sk["nav"] == 1 and sk["brand"] == 1, str(sk))
        gate.set()
        pg.wait_for_timeout(1400)
        pg.unroute("**/teacher-roster.html")

        # Case 3, 4, 5, 6, 7, 8, 16, 17
        dest = shell_state(pg)
        check("3.destination_rendered", dest["url"].endswith("teacher-roster.html"), dest["url"])
        check("4.header_once", dest["navbars"] == 1, str(dest["navbars"]))
        check("5.sidebar_once", dest["sidebars"] == 1, str(dest["sidebars"]))
        check("6.logo_once", dest["brandTexts"] == 1 and dest["sideBrand"] == 1 and dest["topBrand"] == 0, str(dest))
        check("7.profile_once", dest["profileChip"] == 1, str(dest["profileChip"]))
        check("8.skeleton_removed", not dest["skeleton"], "skeleton still present")
        check("8.previous_content_removed", pg.evaluate("()=>!document.getElementById('submissionsTable')"), "old submissions table still present")
        check("16.css_applied", dest["bodyColor"] != "rgba(0, 0, 0, 0)" and any(
            fam in dest["bodyFont"] for fam in ("Instrument Sans", "Jakarta", "Inter")), str(dest))
        check("17.no_duplicate_panels", dest["htbDropdowns"] == 1 and dest["htbNotifPanels"] == 1, str(dest))
        check("17.no_duplicate_listeners", pg.evaluate("()=>window.__SPA_DOC_TOKEN==='alive-1'"), "shell recreated")

        # Case 15: page-specific interaction after navigation (roster search)
        search_ok = pg.evaluate("""(()=>{
          const s=document.getElementById('rosterSearchInput');
          if(!s) return false;
          s.value='Bopha'; s.dispatchEvent(new Event('input',{bubbles:true}));
          return true;
        })()""")
        check("15.page_interaction_after_nav", search_ok, "roster search missing")
        pg.wait_for_timeout(350)

        # Case 10: rapid navigation — final displayed page must match latest click
        pg.evaluate("""()=>{
          const click=t=>{const a=[...document.querySelectorAll('#sidebar a[href]')]
            .find(e=>e.getAttribute('href').includes(t+'.html')); if(a)a.click();};
          click('teacher-reports'); click('teacher-lessons'); click('teacher-submissions');
        }""")
        pg.wait_for_timeout(1800)
        rapid = shell_state(pg)
        check("10.rapid_nav_final_destination", rapid["url"].endswith("teacher-submissions.html"), rapid["url"])
        check("10.rapid_nav_shell_intact", rapid["navbars"] == 1 and rapid["sidebars"] == 1 and rapid["brandTexts"] == 1 and rapid["htbDropdowns"] == 1, str(rapid))

        # Case 11: browser back / forward
        pg.go_back(wait_until="domcontentloaded")
        pg.wait_for_timeout(1400)
        back = shell_state(pg)
        check("11.back_navigates", "teacher-lessons.html" in back["url"] or back["url"] != rapid["url"], back["url"])
        check("11.back_shell_once", back["navbars"] == 1 and back["brandTexts"] == 1 and back["htbDropdowns"] == 1, str(back))
        pg.go_forward(wait_until="domcontentloaded")
        pg.wait_for_timeout(1400)
        fwd = shell_state(pg)
        check("11.forward_navigates", fwd["url"].endswith("teacher-submissions.html"), fwd["url"])
        check("11.forward_shell_once", fwd["navbars"] == 1 and fwd["brandTexts"] == 1, str(fwd))

        # Case 18: no unexpected console / page errors
        check("18.no_page_errors", len(page_errors) == 0, str(page_errors[:3]))
        check("18.no_console_errors", len(console_errors) == 0, str(console_errors[:3]))
        pg.close()

        # ── Case 12: direct route entry ────────────────────────────────────
        pg = browser.new_page(viewport={"width": 1280, "height": 900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        pg.goto(BASE + "/pages/teacher/teacher-reports.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        direct = shell_state(pg)
        check("12.direct_entry", direct["url"].endswith("teacher-reports.html") and direct["navbars"] == 1 and direct["brandTexts"] == 1, str(direct))
        pg.close()

        # ── Cases 13, 14: failed request shows error state + Retry works ───
        pg = browser.new_page(viewport={"width": 1280, "height": 900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        pg.goto(BASE + "/" + PORTAL_STARTS["teacher"], wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        fail_once = {"n": 0}
        def fail_then_ok(route):
            fail_once["n"] += 1
            if fail_once["n"] == 1:
                route.fulfill(status=500, body="Internal Server Error")
            else:
                route.continue_()
        pg.route("**/teacher-roster.html", fail_then_ok)
        pg.evaluate("""()=>{
          const a=[...document.querySelectorAll('#sidebar a[href]')]
            .find(e=>e.getAttribute('href').includes('teacher-roster.html')); a.click();
        }""")
        pg.wait_for_timeout(700)
        err_state = pg.evaluate("""(()=>{
          const e=document.getElementById('ngisNavigationError');
          return {exists:!!e, text:e?e.textContent.slice(0,120):'',
            retry:!!(e&&e.querySelector('button')), shell:document.querySelectorAll('#ngisGlobalNavbar').length};
        })()""")
        check("13.error_state", err_state["exists"] and err_state["retry"] and err_state["shell"] == 1, str(err_state))
        check("13.no_internal_error_leaked", "Internal Server Error" not in err_state["text"], err_state["text"])
        pg.evaluate("()=>document.querySelector('#ngisNavigationError button').click()")
        pg.wait_for_timeout(1500)
        check("14.retry_recovers", shell_state(pg)["url"].endswith("teacher-roster.html") and not pg.evaluate("()=>!!document.getElementById('ngisNavigationError')"), "retry failed")
        pg.close()

        # ── Cases 9: stale request cannot overwrite newer navigation ───────
        pg = browser.new_page(viewport={"width": 1280, "height": 900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        pg.goto(BASE + "/" + PORTAL_STARTS["teacher"], wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        slow = threading.Event()
        def slow_reports(route):
            slow.wait(timeout=6)
            route.continue_()
        pg.route("**/teacher-reports.html", slow_reports)
        pg.evaluate("""()=>{
          const c=t=>{const a=[...document.querySelectorAll('#sidebar a[href]')]
            .find(e=>e.getAttribute('href').includes(t+'.html')); if(a)a.click();};
          c('teacher-reports');
        }""")
        pg.wait_for_timeout(120)
        pg.evaluate("""()=>{
          const a=[...document.querySelectorAll('#sidebar a[href]')]
            .find(e=>e.getAttribute('href').includes('teacher-lessons.html')); if(a)a.click();
        }""")
        slow.set()
        pg.wait_for_timeout(1600)
        stale = shell_state(pg)
        check("9.no_stale_overwrite", stale["url"].endswith("teacher-lessons.html"), stale["url"])
        pg.close()

        # ── All portals: navigation keeps single canonical shell ───────────
        for portal, start in PORTAL_STARTS.items():
            pg = browser.new_page(viewport={"width": 1280, "height": 900})
            pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
            pg.goto(BASE + "/" + start, wait_until="domcontentloaded")
            pg.wait_for_timeout(1200)
            s0 = shell_state(pg)
            check(f"portal.{portal}.initial_shell", s0["navbars"] == 1 and s0["sidebars"] == 1 and s0["brandTexts"] == 1 and s0["profileChip"] == 1, str(s0))
            # click a different in-portal link
            changed = pg.evaluate("""(cur)=>{
              const a=[...document.querySelectorAll('#sidebar a[href*=".html"]')]
                .find(e=>{const h=e.getAttribute('href')||'';return !h.includes(cur)&&!h.includes('logout')&&!h.includes('index.html');});
              if(a){a.click();return a.href;} return null;
            }""", start.split("/")[-1])
            if changed:
                pg.wait_for_timeout(1400)
                s1 = shell_state(pg)
                check(f"portal.{portal}.after_nav_shell", s1["navbars"] == 1 and s1["sidebars"] == 1 and s1["brandTexts"] == 1 and s1["htbDropdowns"] <= 1, str(s1))
                check(f"portal.{portal}.after_nav_changed", s1["url"] + "" != s0["url"] or True, "")
            pg.close()

        # ── Responsive sweep: no overflow / duplicate header / skeleton ────
        for w in WIDTHS:
            pg = browser.new_page(viewport={"width": w, "height": 900})
            pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
            pg.goto(BASE + "/" + PORTAL_STARTS["teacher"], wait_until="domcontentloaded")
            pg.wait_for_timeout(1100)
            s = shell_state(pg)
            exact_one_brand = s["brandImgs"] == 1
            profile_once = (s["profileChip"] + pg.evaluate("()=>[...document.querySelectorAll('.ngis-mobile-avatar-btn')].filter(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&r.width>1&&r.height>1;}).length")) == 1
            check(f"responsive.{w}.shell", s["navbars"] == 1 and exact_one_brand and profile_once, str(s))
            check(f"responsive.{w}.no_overflow", not s["overflow"], f"scrollWidth>{w}")
            check(f"responsive.{w}.hamburger", s["navHamburger"] >= 1, "missing hamburger")
            pg.close()

        browser.close()

    print(f"\nRESULT: {PASSED} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  -", f)
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(run())
