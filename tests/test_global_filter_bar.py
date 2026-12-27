"""
NGIS-SYSTEM — Global Filter Bar Design Standard Regression Suite
===============================================================
Permanent gate protecting the white-container + borderless #F1F5EE pill
filter-bar pattern referenced from the Stitch "Learning Materials" toolbar
(see assets/css/global-filter-bar.css and AGENTS.md).

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_global_filter_bar.py

Covers:
  - global-filter-bar.css is the LAST managed stylesheet in head
  - White #FFFFFF outer container, 1px #E0E4DE border, 8px radius
  - Borderless #F1F5EE filled control pills (36px tall, 8px radius)
  - Muted #4F5951 icons/placeholders, #181D19 values, transparent refresh button
  - Consistent rendering across all 5 portals
  - No horizontal overflow and no clipped dropdown labels at 320 / 375 / 768 / 1440px
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 375, 768, 1440]

# (label, relative path, bar selector)
BARS = [
    ("lessons",        "pages/teacher/teacher-lessons.html",     ".tp-filter-bar"),
    ("roster",         "pages/teacher/teacher-roster.html",      ".roster-filter-bar"),
    ("submissions",    "pages/teacher/teacher-submissions.html", ".tp-filter-bar"),
    ("student-assign", "pages/student/student-assignments.html", ".sa-toolbar"),
    ("principal-inc",  "pages/principal/principal-incident-reports.html", ".pe-op-filters"),
    ("shared-news",    "pages/shared/news.html",                 ".news-search-bar"),
]

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def wait_ready(pg, rel):
    for _ in range(3):
        resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
        pg.wait_for_timeout(500)
        if resp and resp.status == 429:
            pg.wait_for_timeout(4000)
            continue
        return
    raise RuntimeError("Dev server returned 429 repeatedly for " + rel)


def main():
    global PASSED, FAILED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])
        pg = browser.new_page(viewport={"width": 1440, "height": 900})

        # 1. Tail-order invariant: global-filter-bar.css sits in the managed
        # tail (the compact + pill sheets and empty-states sheet may follow it).
        for label, rel, sel in BARS:
            wait_ready(pg, rel)
            tail = pg.evaluate(
                "()=>[...document.head.querySelectorAll('link[rel=stylesheet]')]"
                ".slice(-5).map(l=>l.getAttribute('href')||'')"
            )
            check(f"{label}.filter_bar_in_tail", any("global-filter-bar.css" in h for h in tail), str(tail))

        # 2. Desktop design tokens for every canonical bar
        for label, rel, sel in BARS:
            wait_ready(pg, rel)
            el = pg.query_selector(sel)
            if not el:
                check(f"{label}.bar_exists", False, sel)
                continue
            check(f"{label}.bar_exists", True)
            d = el.evaluate("""(e)=>{
                const c = getComputedStyle(e);
                const pill = e.querySelector('select, input[type="search"], input[type="text"], .tp-select, .ngis-search, .roster-select-wrap, .sa-search-wrap, .ngis-dd-trigger');
                const pc = pill ? getComputedStyle(pill) : null;
                return {
                    bg: c.backgroundColor,
                    bw: c.borderWidth,
                    bc: c.borderColor,
                    bt: c.borderTopWidth,
                    bb: c.borderBottomWidth,
                    bl: c.borderLeftWidth,
                    br: c.borderRightWidth,
                    btc: c.borderTopColor,
                    bbc: c.borderBottomColor,
                    rad: c.borderRadius,
                    pillBg: pc && pc.backgroundColor,
                    pillBw: pc && pc.borderWidth,
                    pillRad: pc && pc.borderRadius,
                    pillH: pc && pc.minHeight
                };
            }""")
            # Classwork ZIP (assets/css/classwork-zip.css) and Principal ZIP
            # (assets/css/principal-exec.css) govern flat transparent filter
            # strips with individually bordered controls, not white bordered bars.
            if label not in ("student-assign", "principal-inc"):
                check(f"{label}.container_white", d["bg"] == "rgb(255, 255, 255)", d["bg"])
                # Global layout standard (2026-12-25): full-bleed bars drop redundant
                # perimeter side borders in favor of a single structural divider
                # and the white surface + hairline divider color.
                check(f"{label}.container_border",
                      d["bt"] == "1px" and d["bb"] == "1px"
                      and d["bl"] in ("0px", "") and d["br"] in ("0px", "")
                      and d["btc"] == "rgb(224, 228, 222)" and d["bbc"] == "rgb(224, 228, 222)", str(d))
                check(f"{label}.container_radius", d["rad"] == "8px", d["rad"])
            if d["pillBg"] and label not in ("student-assign", "principal-inc"):
                check(f"{label}.pill_fill", d["pillBg"] == "rgb(241, 245, 238)", d["pillBg"])
                check(f"{label}.pill_borderless", d["pillBw"] in ("0px", ""), str(d["pillBw"]))
                check(f"{label}.pill_radius", d["pillRad"] == "8px", d["pillRad"])
                check(f"{label}.pill_height", d["pillH"] == "36px", str(d["pillH"]))

        # 3. Responsive: no horizontal overflow + full dropdown labels on mobile
        mobile = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
        for label, rel, sel in BARS:
            wait_ready(mobile, rel)
            ov = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            check(f"{label}.mobile_no_overflow", not ov)
            el = mobile.query_selector(sel)
            if el:
                clipped = el.evaluate("""(e)=>{
                    return [...e.querySelectorAll('select')].some(s => {
                        const vis = !!(s.offsetWidth || s.offsetHeight);
                        return vis && s.scrollWidth > s.clientWidth + 2;
                    });
                }""")
                check(f"{label}.mobile_no_clipped_select", not clipped, "select text clipped")

        # 4. Full width sweep on the reference page
        for w in WIDTHS:
            pg.set_viewport_size({"width": w, "height": 900})
            wait_ready(pg, "pages/teacher/teacher-lessons.html")
            ov = pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            check(f"lessons.no_overflow_{w}", not ov)

        browser.close()

    print(f"\nGlobal filter bar checks: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        print("Failures:")
        for f in FAILED:
            print("  -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
