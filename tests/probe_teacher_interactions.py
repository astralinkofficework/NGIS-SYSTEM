"""
Probe: Teacher Portal toast consistency, interaction safety and responsiveness.

Locks stabilization spec §§14–17:
  * one compact toast surface, deduplicated per operation, semantic icons
  * mobile toasts clear of the bottom dock
  * reduced-motion is respected
  * every teacher page renders without horizontal overflow at 320–1440
  * mobile navigation affordance exists on every page
  * no dead links / empty click handlers / console errors
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/"
PAGES = sorted(p.name for p in Path("pages/teacher").glob("*.html"))
SAMPLE = BASE + "teacher-roster.html"
WIDTHS = (320, 390, 768, 1024, 1440)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("  — " + str(detail) if detail else ""))


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── Toast behaviour ────────────────────────────────────────────────
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(SAMPLE, wait_until="networkidle")
        pg.wait_for_timeout(700)

        pg.evaluate("""() => {
          document.querySelectorAll('#ngisToastContainer .ngis-toast').forEach(n => n.remove());
          window.toast('Examination rescheduled', 'success');
          window.toast('Examination rescheduled', 'success');
          window.toast('Upload failed', 'error');
        }""")
        pg.wait_for_timeout(200)
        # The rich toast renders title + a "×" dismiss glyph; compare titles only.
        texts = pg.evaluate("""() => [...document.querySelectorAll('#ngisToastContainer .ngis-toast')]
          .map(n => ((n.querySelector('.ngis-toast-title') || n).textContent || '').replace(/\\s+/g, ' ').trim())""")
        check("toast: duplicate notification suppressed", texts.count("Examination rescheduled") == 1, texts)
        classes = pg.evaluate("""() => [...document.querySelectorAll('#ngisToastContainer .ngis-toast')]
          .map(n => n.className)""")
        check("toast: semantic success/error classes", any("success" in c for c in classes)
              and any("error" in c for c in classes), classes)
        icons = pg.evaluate("""() => [...document.querySelectorAll('#ngisToastContainer .ngis-toast svg, #ngisToastContainer .material-symbols-outlined')]
          .map(n => n.tagName.toLowerCase())""")
        check("toast: thin icon glyph present", len(icons) >= 2, icons[:4])
        placement = pg.evaluate("""() => {
          const c = document.getElementById('ngisToastContainer');
          const s = getComputedStyle(c); return {position:s.position, bottom:s.bottom, right:s.right};
        }""")
        check("toast: single floating container", placement["position"] == "fixed", placement)
        check("toast: no JS errors", not errs, errs[:2])
        ctx.close()

        # Reduced motion
        rctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        rp = rctx.new_page()
        rp.goto(SAMPLE, wait_until="networkidle")
        rp.wait_for_timeout(600)
        rp.evaluate("window.toast('Reduced motion check', 'info')")
        rp.wait_for_timeout(120)
        anim = rp.evaluate("""() => {
          const t = document.querySelector('#ngisToastContainer .ngis-toast');
          return t ? getComputedStyle(t).animationName : 'missing';
        }""")
        check("toast/animation: reduced-motion honoured", anim in ("none", "missing"), anim)
        rctx.close()

        # Mobile toast clearance
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        mp = mctx.new_page()
        mp.goto(SAMPLE, wait_until="networkidle")
        mp.wait_for_timeout(600)
        mp.evaluate("window.toast('Saved', 'success')")
        mp.wait_for_timeout(150)
        clear = mp.evaluate("""() => {
          const c = document.getElementById('ngisToastContainer');
          const r = c.getBoundingClientRect();
          const dock = document.getElementById('ngisChipDock') || document.getElementById('mobBottomNav');
          const dr = dock && getComputedStyle(dock).display !== 'none' ? dock.getBoundingClientRect() : null;
          return {bottom: Math.round(r.bottom), dockTop: dr ? Math.round(dr.top) : null};
        }""")
        check("toast/mobile: clears the bottom dock",
              clear["dockTop"] is None or clear["bottom"] <= clear["dockTop"] + 1, clear)
        mctx.close()

        # ── Teacher-wide responsive / interaction sweep ────────────────────
        for width in WIDTHS:
            c = browser.new_context(viewport={"width": width, "height": 900})
            page = c.new_page()
            page_errors = []
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            for name in PAGES:
                page.goto(BASE + name + ("?id=SID-demo-15" if name == "teacher-student-profile.html" else ""),
                          wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(260)
                ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(f"{width}px {name}: no horizontal overflow", ov <= 1, f"{ov}px")
                if width <= 1024:
                    has_menu = page.evaluate(
                        "document.querySelectorAll('[data-action=toggle-sidebar]').length > 0")
                    check(f"{width}px {name}: hamburger available", has_menu)
            check(f"{width}px teacher portal: no JS errors", not page_errors, page_errors[:2])
            c.close()

        # Source guards: no dead interactive placeholders
        src = "\n".join(pth.read_text(encoding="utf-8") for pth in Path("pages/teacher").glob("*.html"))
        check("interactions: no empty onclick handlers", 'onclick=""' not in src)
        check("interactions: no placeholder '#' links", 'href="#"' not in src)
        browser.close()

    fails = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    if fails:
        print("Failures: " + "; ".join(fails[:40]))
        sys.exit(1)


run()
