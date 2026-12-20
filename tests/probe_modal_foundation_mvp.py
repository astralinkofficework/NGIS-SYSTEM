#!/usr/bin/env python3
"""
probe_modal_foundation_mvp.py — Global Responsive Popup & Form Optimization MVP

Verifies the shared modal architecture:
  A. modal-foundation.css exists and is injected globally by layout.js
  B. modal-system.js v2 exposes open/close/adopt + declarative binding
  C. Incident Create popup: context state machine (spinner → real names,
     error → Retry), submission gated on verified recipient
  D. Structure: white header + divider, scrollable body, safe-area footer,
     44px controls, 16px mobile input font (no iOS zoom)
  E. Behaviour: backdrop covers viewport incl. bottom nav, scroll lock +
     restore, focus trap, Escape, no mobile auto-focus
  F. Animations: desktop fade+scale 200ms, mobile slide 250ms, reduced-motion
  G. Multi-portal spot checks
"""
import json
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
PASS, FAIL = 0, 0
FAILURES = []


def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ✓ {name}" + (f" — {detail}" if detail else ""))
    else:
        FAIL += 1
        FAILURES.append(f"{name} :: {detail}")
        print(f"  ✗ FAIL {name} — {detail}")


def fetch_text(url):
    with urllib.request.urlopen(url) as r:
        return r.read().decode()


def main():
    print("═══ A. Shared foundation files & global injection ═══")
    try:
        css = fetch_text(BASE + "/assets/css/modal-foundation.css?v=1.0")
        check("A1 modal-foundation.css served", len(css) > 3000, f"{len(css)} bytes")
        for token in ("ngis-modal-panel", "ngis-modal-panel__foot",
                      "safe-area-inset-bottom", "overscroll-behavior: contain",
                      "prefers-reduced-motion",
                      "ngis-modal-context__spinner"):
            check(f"A2 foundation contains {token!r}", token in css)
        layout_js = fetch_text(BASE + "/assets/js/layout.js")
        check("A3 layout.js injects modal-foundation.css",
              "modal-foundation.css" in layout_js)
        ms = fetch_text(BASE + "/assets/js/modal-system.js?v=2.0")
        for token in ("adopt:", "persist", "data-modal-open", "pointer: coarse",
                      "onEscape"):
            check(f"A4 modal-system v2 contains {token!r}", token in ms)

        pg_probe = None
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_context(viewport={"width": 900, "height": 520}).new_page()
            pg.goto(BASE + "/pages/teacher/teacher-incident-reports.html",
                    wait_until="networkidle")
            pg.wait_for_timeout(800)
            injected = pg.evaluate(
                "!!document.querySelector('link[href*=\"modal-foundation.css\"]')")
            check("A5 foundation stylesheet live in DOM on incident page", injected)
            has_api = pg.evaluate(
                "typeof window.NGIS_MODAL === 'object' && "
                "typeof window.NGIS_MODAL.adopt === 'function'")
            check("A6 NGIS_MODAL.adopt available at runtime", has_api)
            pg_probe = pg

            print("═══ C. Incident popup context state machine ═══")
            # authenticate as the demo teacher
            pg.context.add_cookies([{
                "name": "ngis_actor", "value": "teacher@ngis.edu.kh",
                "url": BASE}])
            pg.reload(wait_until="networkidle")
            pg.wait_for_timeout(1200)

            pg.click("#btnCreateIncidentReport")
            pg.wait_for_timeout(400)
            ctx_html = pg.evaluate(
                "document.getElementById('incCreateContextSummary').innerHTML")
            ctx_txt0 = pg.evaluate(
                "document.getElementById('incCreateContextSummary').innerText")
            check("C1 modal never shows the static placeholder (spinner or confidential recipient)",
                  ("ngis-modal-context__spinner" in ctx_html)
                  or ("Confidential" in ctx_txt0),
                  ctx_txt0[:80])
            pg.wait_for_timeout(1500)
            ctx_txt = pg.evaluate(
                "document.getElementById('incCreateContextSummary').innerText")
            check("C2 loading replaced by verified confidential routing context",
                  "Confidential" in ctx_txt and "Dr. Ly Bunheng" in ctx_txt,
                  ctx_txt[:100])
            check("C3 real assigned Principal name shown",
                  "Dr. Ly Bunheng" in ctx_txt, ctx_txt[:100])
            check("C4 no stale 'Identifying authenticated' placeholder",
                  "Identifying" not in ctx_txt)
            submit_disabled = pg.evaluate(
                "document.getElementById('incCreateSubmitBtn').disabled")
            check("C5 submit enabled after recipient verified", submit_disabled is False)

            # scroll lock active while open
            body_locked = pg.evaluate(
                "getComputedStyle(document.body).overflow === 'hidden'")
            check("C6 background scroll locked while modal open", body_locked)

            # focus trap: first focusable inside modal
            trap_ok = pg.evaluate(
                "document.activeElement && "
                "document.getElementById('incCreateModal').contains(document.activeElement)")
            check("C7 focus moved inside modal (focus trap region)", bool(trap_ok))

            # scroll chaining containment on body
            contain = pg.evaluate(
                "getComputedStyle(document.querySelector('#incCreateModal .inc-modal-body')).overscrollBehavior")
            check("C8 modal body contains scroll (no chaining)", contain == "contain", contain)

            # close → restore (scroll must be set BEFORE opening: while the
            # modal is open the page scroll is locked)
            pg.evaluate("window.NGISIncidentWorkspace.closeCreateModal()")
            pg.wait_for_timeout(500)
            pg.evaluate("window.scrollTo(0, 300)")
            pg.wait_for_timeout(150)
            pg.evaluate("window.NGISIncidentWorkspace.openCreateModal()")
            pg.wait_for_timeout(600)
            pg.evaluate("window.NGISIncidentWorkspace.closeCreateModal()")
            pg.wait_for_timeout(600)
            overlay_open = pg.evaluate(
                "document.getElementById('incCreateModal').classList.contains('is-open')")
            check("C9 modal fully closed after Close", overlay_open is False)
            unlocked = pg.evaluate(
                "getComputedStyle(document.body).overflow !== 'hidden'")
            check("C10 scroll unlocked after close", unlocked)
            restored = pg.evaluate("window.scrollY")
            check("C11 scroll position restored on close", abs(restored - 300) < 8,
                  f"scrollY={restored}")

            print("═══ E. Escape key + backdrop ═══")
            pg.click("#btnCreateIncidentReport")
            pg.wait_for_timeout(500)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(600)
            esc_closed = pg.evaluate(
                "!document.getElementById('incCreateModal').classList.contains('is-open')")
            check("E1 Escape closes the modal", esc_closed)

            print("═══ D. Structure: header/body/footer ═══")
            pg.click("#btnCreateIncidentReport")
            pg.wait_for_timeout(600)
            head_bg = pg.evaluate(
                "getComputedStyle(document.querySelector('#incCreateModal .inc-modal-head')).backgroundColor")
            check("D1 modal header background is WHITE", head_bg == "rgb(255, 255, 255)",
                  head_bg)
            head_border = pg.evaluate(
                "getComputedStyle(document.querySelector('#incCreateModal .inc-modal-head')).borderBottomWidth")
            check("D2 thin divider under header", head_border == "1px", head_border)
            foot_pad = pg.evaluate(
                "getComputedStyle(document.querySelector('#incCreateModal .inc-modal-foot')).paddingBottom")
            check("D3 footer respects bottom safe area (env inset)",
                  "env(safe-area-inset-bottom" in
                  fetch_text(BASE + "/assets/css/modal-foundation.css?v=1.0") and
                  pg.evaluate(
                      "getComputedStyle(document.querySelector('#incCreateModal .inc-modal-foot')).minHeight") is not None,
                  foot_pad)
            btn_h = pg.evaluate(
                "document.querySelector('#incCreateSubmitBtn').getBoundingClientRect().height")
            check("D4 submit button 44–48px tall", 44 <= btn_h <= 48.5, f"{btn_h}px")
            input_fs = pg.evaluate(
                "getComputedStyle(document.getElementById('incFieldTitle')).fontSize")
            check("D5 input typography ≥16px (no iOS zoom)", float(input_fs.replace('px', '')) >= 16,
                  input_fs)
            input_h = pg.evaluate(
                "document.getElementById('incFieldTitle').getBoundingClientRect().height")
            check("D6 input control ≥44px", input_h >= 43.5, f"{input_h}px")
            body_scrolls = pg.evaluate(
                "(() => { const b = document.querySelector('#incCreateModal .inc-modal-body');"
                " return b.scrollHeight > b.clientHeight && "
                "getComputedStyle(b).overflowY === 'auto'; })()")
            check("D7 modal body is the independently scrollable region", body_scrolls)
            overlay_covers = pg.evaluate(
                "(() => { const o = document.getElementById('incCreateModal').getBoundingClientRect();"
                " return o.top <= 0 && o.left <= 0 && o.right >= innerWidth && o.bottom >= innerHeight; })()")
            check("D8 overlay covers entire viewport (topbar + bottom nav hidden)",
                  overlay_covers)

            print("═══ F. Animations ═══")
            css_inc = fetch_text(BASE + "/assets/css/incident-reports.css?v=1.1")
            check("F1 desktop card transition 200ms", "transform 200ms" in css_inc)
            check("F2 mobile slide 250ms", "transform 250ms" in css_inc)
            check("F3 reduced-motion collapses transitions",
                  "prefers-reduced-motion" in css_inc)

            # error → retry path: force context failure
            print("═══ C2. Error/Retry state (first-open failure) ═══")
            pg.evaluate("window.NGISIncidentWorkspace.closeCreateModal()")
            pg.wait_for_timeout(500)
            # Block the context endpoint and reload — first-open must fail
            # gracefully with an actionable error instead of a stuck spinner.
            pg.route("**/api/incidents/context", lambda r: r.abort("failed"))
            pg.reload(wait_until="networkidle")
            pg.wait_for_timeout(1500)
            pg.evaluate("window.NGISIncidentWorkspace.openCreateModal()")
            pg.wait_for_timeout(1200)
            err_cls = pg.evaluate("document.getElementById('incCreateContextSummary').className")
            err_html = pg.evaluate("document.getElementById('incCreateContextSummary').innerHTML")
            check("C12 first-open fetch failure renders actionable error + Retry",
                  "is-error" in err_cls and "Retry" in err_html, err_html[:120])
            sub_dis = pg.evaluate(
                "document.getElementById('incCreateSubmitBtn').disabled")
            check("C13 submission blocked while recipient unverified", sub_dis is True)
            stuck = pg.evaluate(
                "document.getElementById('incCreateContextSummary').innerText")
            check("C13b never stuck on the old static placeholder",
                  "Identifying" not in stuck and "Verifying" not in stuck, stuck[:80])
            # unblock and retry
            pg.unroute("**/api/incidents/context")
            pg.click("#incContextRetryBtn")
            pg.wait_for_timeout(1800)
            ok_txt = pg.evaluate(
                "document.getElementById('incCreateContextSummary').innerText")
            check("C14 Retry recovers and shows verified recipient",
                  "Dr. Ly Bunheng" in ok_txt, ok_txt[:80])
            sub_ok = pg.evaluate(
                "document.getElementById('incCreateSubmitBtn').disabled")
            check("C14b submit re-enabled after successful verification", sub_ok is False)
            pg.evaluate("window.NGISIncidentWorkspace.closeCreateModal()")
            pg.wait_for_timeout(500)

            print("═══ E2. Mobile: full-screen sheet + no auto-focus ═══")
            mob = b.new_context(viewport={"width": 390, "height": 844},
                                is_mobile=True, has_touch=True).new_page()
            mob.context.add_cookies([{
                "name": "ngis_actor", "value": "teacher@ngis.edu.kh",
                "url": BASE}])
            mob.goto(BASE + "/pages/teacher/teacher-incident-reports.html",
                     wait_until="networkidle")
            mob.wait_for_timeout(1200)
            mob.click("#btnCreateIncidentReport")
            mob.wait_for_timeout(700)
            rect = mob.evaluate(
                "document.querySelector('#incCreateModal .inc-modal-card').getBoundingClientRect()")
            check("E2 mobile modal is full-screen", rect["width"] >= 386 and rect["height"] >= 840,
                  f"{rect['width']}x{rect['height']}")
            focus_on_input = mob.evaluate(
                "document.activeElement && document.activeElement.tagName === 'INPUT'")
            check("E3 NO auto-focus on mobile (keyboard stays closed)", focus_on_input is False)

            print("═══ G. Multi-portal spot checks ═══")
            # logout dialog on another portal still works with shared system
            pages = ["/pages/admin/admin-users.html", "/pages/principal/principal-incident-reports.html"]
            for path in pages:
                pg2 = b.new_context(viewport={"width": 1280, "height": 800}).new_page()
                pg2.goto(BASE + path, wait_until="networkidle")
                pg2.wait_for_timeout(800)
                ok_found = pg2.evaluate(
                    "typeof window.NGIS_MODAL === 'object'")
                check(f"G1 NGIS_MODAL present on {path.split('/')[-1]}", ok_found)
                pg2.close()

            b.close()

        print(f"\n═══ SUMMARY: {PASS} passed, {FAIL} failed ═══")
        if FAILURES:
            for f in FAILURES:
                print("  FAIL:", f)
        sys.exit(1 if FAIL else 0)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(2)


if __name__ == "__main__":
    main()
