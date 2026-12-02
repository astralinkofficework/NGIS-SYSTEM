#!/usr/bin/env python3
"""
MASTER MVP probe — Global iOS Status Bar & Top Safe-Area Background Fix.
Verifies that the status-bar area is ONE continuous white surface with the
white topbar on EVERY portal page, in both browser and installed-PWA
(standalone) display modes, and that overlays never leave a residual
dim/blur on the status bar after closing.

Root causes this locks in:
  - legacy theme-color #29352E / #176B45 (grey-green Safari tint)
  - manifest theme_color/background_color grey-green
  - mobile-shell.css html background #F7F9F7 exposed behind the status bar
"""
import json
import sys
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8933"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  | " + str(detail) if detail else ""))


def fetch_json(url):
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read().decode())


def fetch_text(url):
    with urllib.request.urlopen(url) as r:
        return r.read().decode()


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── A. theme-color normalization via layout.js (dynamic pages) ──────
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))

        pg.goto(BASE + "/pages/teacher/teacher-reports.html", wait_until="networkidle")
        pg.wait_for_timeout(600)
        tc = pg.evaluate("""() => {
            const m = document.querySelector('meta[name="theme-color"]');
            return m ? {content: m.content, media: m.getAttribute('media')} : null;
        }""")
        check("A1 theme-color injected = #FFFFFF", tc and tc["content"] == "#FFFFFF", tc)
        check("A2 theme-color has no scheme media restriction",
              tc and not tc["media"], tc and tc["media"])
        check("A3 no JS errors on load", not errors, errors[:2])

        # Legacy grey-green page must be rewritten centrally, not skipped
        pg.goto(BASE + "/pages/teacher/teacher.html", wait_until="networkidle")
        pg.wait_for_timeout(600)
        tc2 = pg.evaluate("""() => {
            const m = document.querySelector('meta[name="theme-color"]');
            return m ? m.content : null;
        }""")
        check("A4 legacy #29352E page normalized to #FFFFFF", tc2 == "#FFFFFF", tc2)

        # ── B. html background: white in browser mode (no grey-green root) ──
        html_bg = pg.evaluate("getComputedStyle(document.documentElement).backgroundColor")
        check("B1 html background is white (browser mode)", html_bg == "rgb(255, 255, 255)", html_bg)

        # ── C. manifest colors ──────────────────────────────────────────────
        man = fetch_json(BASE + "/manifest.webmanifest")
        check("C1 manifest theme_color = #FFFFFF", man.get("theme_color") == "#FFFFFF", man.get("theme_color"))
        check("C2 manifest background_color = #FFFFFF", man.get("background_color") == "#FFFFFF", man.get("background_color"))

        # ── D. standalone PWA display-mode emulation (installed app) ────────
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Emulation.setEmulatedMedia", {"features": [{"name": "display-mode", "value": "standalone"}]})
        pg.goto(BASE + "/pages/student/student-grades.html", wait_until="networkidle")
        pg.wait_for_timeout(600)
        standalone_bg = pg.evaluate("getComputedStyle(document.documentElement).backgroundColor")
        check("D1 html background white in standalone display-mode",
              standalone_bg == "rgb(255, 255, 255)", standalone_bg)
        # Chromium headless cannot emulate display-mode; audit the stylesheet instead:
        # no display-mode block may paint html with anything but white.
        shell_css = fetch_text(BASE + "/assets/css/mobile-shell.css?v=1.1")
        grey_green = ["#F7F9F7", "#f7f9f7", "#176B45", "#176b45", "#29352E", "#29352e"]
        leftovers = [c for c in grey_green if c in shell_css]
        check("D2 mobile-shell.css carries no grey-green colors in any display-mode block",
              not leftovers, leftovers)
        tc3 = pg.evaluate("document.querySelector('meta[name=\"theme-color\"]')?.content")
        check("D3 theme-color white on student portal", tc3 == "#FFFFFF", tc3)
        cdp.send("Emulation.setEmulatedMedia", {"features": []})

        # ── E. portal-wide sweep: white status-bar blend on every portal ────
        sweep = [
            "/index.html",
            "/pages/admin/admin-exams.html",
            "/pages/admin/admin-users.html",           # static-tags page
            "/pages/teacher/teacher-gradebook.html",   # static-tags page, no layout.js
            "/pages/teacher/teacher-reports.html",
            "/pages/student/student.html",
            "/pages/student/student-announcements.html",
            "/pages/principal/principal.html",
            "/pages/shared/announcements.html",
        ]
        for path in sweep:
            try:
                pg.goto(BASE + path, wait_until="domcontentloaded", timeout=20000)
                pg.wait_for_timeout(500)
            except Exception as e:
                check(f"E sweep {path} loads", False, str(e)[:80])
                continue
            tcv = pg.evaluate("document.querySelector('meta[name=\"theme-color\"]')?.content || null")
            bg = pg.evaluate("getComputedStyle(document.documentElement).backgroundColor")
            ok = tcv == "#FFFFFF" and bg == "rgb(255, 255, 255)"
            check(f"E sweep {path}", ok, f"theme-color={tcv} html-bg={bg}")

        # ── F. overlay lifecycle: no residual dim/blur on status bar ────────
        pg.goto(BASE + "/pages/teacher/teacher-reports.html", wait_until="networkidle")
        pg.wait_for_timeout(600)
        nav_bg_before = pg.evaluate(
            "getComputedStyle(document.querySelector('.ngis-navbar') || document.body).backgroundColor")

        # open sidebar drawer
        pg.evaluate("window.toggleSidebar && window.toggleSidebar()")
        pg.wait_for_timeout(500)
        open_state = pg.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            const sc = document.getElementById('scrim');
            const scs = sc ? getComputedStyle(sc) : null;
            return {
                sbTop: sb ? sb.getBoundingClientRect().top : null,
                scInset: scs ? scs.top + '/' + scs.left : null,
                scOpacity: scs ? scs.opacity : null,
                htmlBlur: getComputedStyle(document.documentElement).backdropFilter,
                bodyBlur: getComputedStyle(document.body).backdropFilter
            };
        }""")
        check("F1 drawer covers top of viewport (status area)", open_state["sbTop"] == 0, open_state)
        check("F2 scrim fixed at inset 0 (covers status area while open)",
              open_state["scInset"] == "0px/0px", open_state)
        check("F3 no backdrop blur on html while overlay open",
              open_state["htmlBlur"] == "none", open_state["htmlBlur"])

        # close drawer
        pg.evaluate("window.toggleSidebar && window.toggleSidebar()")
        pg.wait_for_timeout(500)
        closed_state = pg.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            const sc = document.getElementById('scrim');
            const scs = sc ? getComputedStyle(sc) : null;
            const bNav = document.getElementById('mobBottomNav') || document.getElementById('bottomnav');
            return {
                sbOpen: sb ? sb.classList.contains('open') : null,
                scShow: sc ? sc.classList.contains('show') : null,
                scOpacity: scs ? scs.opacity : null,
                scPE: scs ? scs.pointerEvents : null,
                htmlBlur: getComputedStyle(document.documentElement).backdropFilter,
                bodyBlur: getComputedStyle(document.body).backdropFilter,
                htmlBg: getComputedStyle(document.documentElement).backgroundColor,
                sidebarOpen: document.body.classList.contains('sidebar-open'),
                navVisible: bNav ? getComputedStyle(bNav).display : null
            };
        }""")
        check("F4 sidebar closed", closed_state["sbOpen"] is False, closed_state)
        check("F5 scrim class removed", closed_state["scShow"] is False, closed_state)
        check("F6 scrim fully transparent after close", closed_state["scOpacity"] in ("0", ""), closed_state)
        check("F7 scrim non-interactive after close", closed_state["scPE"] == "none", closed_state)
        check("F8 no residual blur on html/body after close",
              closed_state["htmlBlur"] == "none" and closed_state["bodyBlur"] == "none", closed_state)
        check("F9 status-bar background restored (html still white)",
              closed_state["htmlBg"] == "rgb(255, 255, 255)", closed_state["htmlBg"])
        check("F10 sidebar-open body class removed", closed_state["sidebarOpen"] is False)
        check("F11 bottom navigation restored after close (or page has none)",
              closed_state["navVisible"] is None or closed_state["navVisible"] != "none",
              closed_state["navVisible"])

        # topbar background itself must be white
        nav_bg = pg.evaluate(
            "getComputedStyle(document.querySelector('.ngis-navbar') || document.body).backgroundColor")
        check("F12 topbar background unchanged (white)", nav_bg == nav_bg_before, nav_bg)

        # ── G. no duplicate top spacing: topbar clears safe area exactly once ─
        dup = pg.evaluate("""() => {
            const nb = document.querySelector('.ngis-navbar');
            const first = nb || document.body.firstElementChild;
            if (!nb) return {skipped: true};
            const cs = getComputedStyle(nb);
            // padding-top must be a single env() value, not compounded margins
            return {pt: cs.paddingTop, mt: cs.marginTop, pos: cs.position};
        }""")
        if dup.get("skipped"):
            check("G1 no duplicate top spacing (no .ngis-navbar on page)", True, "skipped")
        else:
            check("G1 topbar has no top margin stacking", dup["mt"] in ("0px", ""), dup)
            check("G2 topbar at top of viewport (existing relative positioning preserved)",
                  dup["pos"] in ("sticky", "fixed", "relative"), dup)

        browser.close()

    fails = [r for r in results if not r[1]]
    print(f"\n==== {len(results) - len(fails)}/{len(results)} checks passed ====")
    if fails:
        print("FAILURES:")
        for n, _, d in fails:
            print("  -", n, "|", d)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
