"""
NGIS-SYSTEM — Table Row Action Hover Labels Regression Suite
===========================================================
Guards the centralized hover-label system for icon-only action buttons in
table rows (assets/js/action-hover-label.js + assets/css/action-hover-label.css).

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_action_hover_label.py
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
PAGES = [
    ("reports",     "pages/teacher/teacher-reports.html"),
    ("submissions", "pages/teacher/teacher-submissions.html"),
    ("admin-asg",   "pages/admin/admin-assignments.html"),
    ("admin-les",   "pages/admin/admin-lessons.html"),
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
        pg.wait_for_timeout(700)
        if resp and resp.status == 429:
            pg.wait_for_timeout(4000)
            continue
        return
    raise RuntimeError("429 repeatedly for " + rel)


def main():
    global PASSED, FAILED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        for name, rel in PAGES:
            wait_ready(pg, rel)
            check(f"{name}.engine_loaded", pg.evaluate("!!window.__NGIS_ACTION_HOVER_LABEL__"))
            check(f"{name}.css_loaded", pg.evaluate(
                "[...document.querySelectorAll('link[href]')].some(l=>l.href.includes('action-hover-label.css'))"))
            btn = pg.query_selector("tbody .action-icon-btn")
            if not btn:
                check(f"{name}.has_row_action", False, "no tbody .action-icon-btn")
                continue
            check(f"{name}.has_row_action", True)
            aria = (btn.get_attribute("aria-label") or "").strip()
            btn.hover()
            pg.wait_for_timeout(260)
            d = pg.evaluate("""()=>{
                const t=document.getElementById('ngisActionHoverTip');
                if(!t) return null;
                const c=getComputedStyle(t);
                return {text:t.textContent,visible:t.classList.contains('is-visible'),
                        display:c.display,opacity:c.opacity,bg:c.backgroundColor,color:c.color,
                        rect:t.getBoundingClientRect().toJSON()};
            }""")
            check(f"{name}.tip_visible", bool(d and d["visible"] and d["display"] == "block"), str(d))
            if d:
                expected = aria.split(" — ")[0].strip() if " — " in aria else aria
                check(f"{name}.tip_text", d["text"] == expected, f"got '{d['text']}' expected '{expected}'")
                check(f"{name}.tip_dark_surface", d["bg"] == "rgb(41, 53, 46)" and d["color"] == "rgb(255, 255, 255)", str(d))
                check(f"{name}.tip_in_viewport",
                      d["rect"]["left"] >= 0 and d["rect"]["top"] >= 0
                      and d["rect"]["right"] <= 1440 and d["rect"]["bottom"] <= 900, str(d["rect"]))

        # keyboard focus access
        wait_ready(pg, "pages/teacher/teacher-reports.html")
        pg.mouse.move(0, 0)
        pg.evaluate("document.querySelector('tbody .action-icon-btn').focus()")
        pg.wait_for_timeout(220)
        check("focus.tip_visible", pg.evaluate(
            "(()=>{const t=document.getElementById('ngisActionHoverTip');return !!(t&&t.classList.contains('is-visible'));})()"))
        # Escape dismisses
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(80)
        check("escape.tip_hidden", pg.evaluate(
            "(()=>{const t=document.getElementById('ngisActionHoverTip');return !(t&&t.classList.contains('is-visible'));})()"))
        # non-table button does NOT show a tip (zero global hover popups intact)
        pg.hover("header button:not(.action-icon-btn)")
        pg.wait_for_timeout(220)
        check("non_table.no_tip", pg.evaluate(
            "(()=>{const t=document.getElementById('ngisActionHoverTip');return !(t&&t.classList.contains('is-visible'));})()"))

        # touch device suppresses hover label
        mobile = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
        wait_ready(mobile, "pages/teacher/teacher-reports.html")
        mobile.evaluate("""()=>{
            const b=document.querySelector('tbody .action-icon-btn');
            if(b) b.dispatchEvent(new PointerEvent('pointerover',{bubbles:true,pointerType:'touch'}));
        }""")
        mobile.wait_for_timeout(220)
        check("touch.no_tip", mobile.evaluate(
            "(()=>{const t=document.getElementById('ngisActionHoverTip');return !(t&&t.classList.contains('is-visible'));})()"))
        check("mobile.no_overflow", not mobile.evaluate(
            "document.documentElement.scrollWidth > document.documentElement.clientWidth"))
        browser.close()

    print(f"\nAction hover label checks: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
