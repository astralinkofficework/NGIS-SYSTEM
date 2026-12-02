#!/usr/bin/env python3
"""
MASTER MVP probe — Global Mobile Fullscreen, Status Bar & Safe-Area Optimization.
Verifies the centralized mobile-shell architecture (assets/css/mobile-shell.css +
layout.js bootstrap + manifest) across viewports: 320, 375, 390, 430, 768, 1024, 1440, 1920.
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8933"
PAGE = BASE + "/pages/teacher/teacher-reports.html"
ENTRY = BASE + "/index.html"
NO_LAYOUT = BASE + "/pages/teacher/teacher-gradebook.html"  # static-tags page

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  | " + str(detail) if detail else ""))


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── A. Shell bootstrap via layout.js ────────────────────────────────
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(PAGE, wait_until="networkidle")
        pg.wait_for_timeout(800)

        vp_meta = pg.evaluate("document.querySelector('meta[name=\"viewport\"]').content")
        check("A1 viewport-fit=cover present", "viewport-fit=cover" in vp_meta, vp_meta)
        check("A2 manifest link injected", pg.evaluate("!!document.querySelector('link[rel=manifest]')"))
        check("A3 mobile-shell.css loaded",
              pg.evaluate("!!document.querySelector('link[href*=\\'mobile-shell.css\\']')"))
        # Status-bar style must be `default` (iOS paints pure-white bar, dark icons,
        # outside the web viewport). `black-translucent` was the root cause of the
        # recurring grey/green bar bug and is retired (commit 3ebc638).
        check("A4 apple status-bar-style = default (no black-translucent)",
              pg.evaluate("document.querySelector('meta[name=\\'apple-mobile-web-app-status-bar-style\\']')?.content === 'default'"))
        check("A5 no JS errors on load", not errors, errors[:2])

        # html background token (white status-bar blend — no grey strips)
        html_bg = pg.evaluate("getComputedStyle(document.documentElement).backgroundColor")
        check("A6 html carries white status-bar blend", html_bg == "rgb(255, 255, 255)", html_bg)

        # ── B. Sidebar drawer: full-viewport coverage + scroll lock ─────────
        pg.evaluate("window.toggleSidebar && window.toggleSidebar()")
        pg.wait_for_timeout(600)
        geo = pg.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            if (!sb) return null;
            const r = sb.getBoundingClientRect();
            const cs = getComputedStyle(sb);
            return {
                top: r.top, bottom: r.bottom, vh: window.innerHeight,
                pos: cs.position, visible: cs.visibility, bg: cs.backgroundColor,
                pt: cs.paddingTop, pb: cs.paddingBottom
            };
        }""")
        if geo:
            check("B1 sidebar reaches absolute top", abs(geo["top"]) < 1, geo["top"])
            check("B2 sidebar reaches absolute bottom", abs(geo["bottom"] - geo["vh"]) < 1.5,
                  f'{geo["bottom"]} vs {geo["vh"]}')
            check("B3 sidebar fixed + visible", geo["pos"] == "fixed" and geo["visible"] == "visible")
            check("B4 sidebar full-height white surface (spec: white bg top-to-bottom)",
                  geo["bg"] in ("rgb(255, 255, 255)", "rgb(247, 249, 247)"), geo["bg"])
        else:
            check("B1 sidebar exists", False)
        scrim = pg.evaluate("""() => {
            const s = document.getElementById('scrim');
            if (!s) return null;
            const r = s.getBoundingClientRect();
            return { t: r.top, b: r.bottom, w: r.width, vh: window.innerHeight,
                     show: s.classList.contains('show') };
        }""")
        if scrim:
            check("B5 scrim full-viewport coverage",
                  scrim["show"] and abs(scrim["t"]) < 1 and abs(scrim["b"] - scrim["vh"]) < 1.5
                  and scrim["w"] >= 389, scrim)
        dock_hidden = pg.evaluate("getComputedStyle(document.getElementById('ngisChipDock')).display === 'none'")
        check("B6 chip dock hidden while sidebar open", dock_hidden)
        locked = pg.evaluate("getComputedStyle(document.body).overflow === 'hidden' || getComputedStyle(document.documentElement).overflow === 'hidden'")
        check("B7 background scroll locked", locked)
        # close and restore
        pg.evaluate("window.toggleSidebar && window.toggleSidebar()")
        pg.wait_for_timeout(500)
        dock_back = pg.evaluate("getComputedStyle(document.getElementById('ngisChipDock')).display !== 'none'")
        check("B8 dock restored after sidebar close", dock_back)

        # ── C. Modal coverage ───────────────────────────────────────────────
        pg.evaluate("""() => {
            const b = [...document.querySelectorAll('button')].find(x => /Bulk Upload/i.test(x.textContent));
            if (b) b.click();
        }""")
        pg.wait_for_timeout(500)
        modal = pg.evaluate("""() => {
            const bd = document.getElementById('bulkWizardOverlay')
                   || document.querySelector('[role="dialog"]:not([hidden])');
            if (!bd) return null;
            const cs = getComputedStyle(bd);
            const r = bd.getBoundingClientRect();
            const card = bd.querySelector('.bw-card, .modal, .modal-card, [class*=card]');
            const scrollables = [...bd.querySelectorAll('*')].filter(e =>
                ['auto', 'scroll'].includes(getComputedStyle(e).overflowY));
            return { pos: cs.position, t: r.top, b: r.bottom, vh: window.innerHeight,
                     visible: cs.display !== 'none',
                     cardOverflow: card ? getComputedStyle(card).overflowY : null,
                     nScroll: scrollables.length,
                     contained: scrollables.some(e => getComputedStyle(e).overscrollBehavior === 'contain') };
        }""")
        if modal:
            check("C1 modal backdrop fixed full-viewport",
                  modal["pos"] == "fixed" and abs(modal["t"]) < 1 and abs(modal["b"] - modal["vh"]) < 1.5, modal)
            check("C2 modal content scrollable (card or scrollable body)",
                  modal["cardOverflow"] in ("auto", "scroll") or modal["nScroll"] > 0, modal)
        else:
            check("C1 modal opened", False)
        pg.evaluate("""() => { const b=[...document.querySelectorAll('button')].find(x=>/close|cancel/i.test(x.textContent||x.getAttribute('aria-label')||'')); if(b) b.click(); }""")
        pg.wait_for_timeout(400)
        ctx.close()

        # ── D. Keyboard handling (VisualViewport capability) ────────────────
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg2 = ctx2.new_page()
        pg2.goto(PAGE, wait_until="networkidle")
        pg2.wait_for_timeout(600)
        pg2.evaluate("""() => {
            // Simulate keyboard: shrink visualViewport like a real IME
            const vv = window.visualViewport;
            if (vv) { Object.defineProperty(vv, 'height', { value: 520, configurable: true });
                      vv.dispatchEvent(new Event('resize')); }
        }""")
        pg2.wait_for_timeout(300)
        kb = pg2.evaluate("document.body.classList.contains('ngis-kb-open')")
        check("D1 keyboard-open class on shrink", kb)
        dock_kb = pg2.evaluate("getComputedStyle(document.getElementById('ngisChipDock')).display === 'none'")
        check("D2 dock hidden while keyboard open", dock_kb)
        ctx2.close()

        # ── E. Static-tag pages (no layout.js) + entry page ─────────────────
        pg3 = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        pg3.goto(NO_LAYOUT, wait_until="networkidle")
        pg3.wait_for_timeout(400)
        check("E1 static page has manifest link", pg3.evaluate("!!document.querySelector('link[rel=manifest]')"))
        check("E2 static page has shell css", pg3.evaluate("!!document.querySelector('link[href*=\\'mobile-shell.css\\']')"))
        check("E3 static page viewport-fit=cover", "viewport-fit=cover" in pg3.evaluate("document.querySelector('meta[name=viewport]').content"))
        pg3.goto(ENTRY, wait_until="networkidle")
        pg3.wait_for_timeout(400)
        check("E4 index.html has manifest + shell",
              pg3.evaluate("!!document.querySelector('link[rel=manifest]') && !!document.querySelector('link[href*=\\'mobile-shell.css\\']')"))
        pg3.close()

        # ── F. Width sweep: no horizontal overflow ──────────────────────────
        for w in (320, 375, 390, 430, 768, 1024, 1440, 1920):
            c = browser.new_context(viewport={"width": w, "height": 900})
            pge = c.new_page()
            pge.goto(PAGE, wait_until="networkidle")
            pge.wait_for_timeout(500)
            over = pge.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"F {w}px no horizontal overflow", not over)
            c.close()

        browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n=== {len(results) - len(failed)}/{len(results)} passed ===")
    if failed:
        for n, _, d in failed:
            print("FAILED:", n, d)
        sys.exit(1)


if __name__ == "__main__":
    run()
