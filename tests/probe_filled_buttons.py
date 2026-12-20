"""Global Filled-Button System regression probe.

Verifies that buttons across every portal have an intentional filled
background, moderate radius, no gradients/circular overlays, shade-only hover,
accessible focus, disabled/loading states, responsive geometry and that
existing button interactions still work. Uses the live dev server.
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE", "http://127.0.0.1:3000")
SHOTS = os.path.join(os.path.dirname(__file__), "..", "scratch", "button-audit")
VIEWPORTS = [(320, 740), (360, 780), (375, 812), (390, 844), (430, 932),
             (768, 1024), (1024, 768), (1280, 900), (1440, 900), (1920, 1080)]

PAGES = [
    ("student", "/pages/student/student.html"),
    ("student", "/pages/student/student-assignments.html"),
    ("student", "/pages/student/student-lost-found.html"),
    ("teacher", "/pages/teacher/teacher.html"),
    ("teacher", "/pages/teacher/teacher-exams.html"),
    ("teacher", "/pages/teacher/teacher-roster.html"),
    ("teacher", "/pages/teacher/teacher-reports.html"),
    ("admin", "/pages/admin/admin.html"),
    ("admin", "/pages/admin/admin-users-students.html"),
    ("principal", "/pages/principal/principal.html"),
    ("principal", "/pages/principal/principal-exams.html"),
    ("shared", "/pages/shared/announcements.html"),
]

AUDIT = """() => {
  const isVisible = (el) => {
    const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' &&
           s.display !== 'none' && Number(s.opacity) > 0.05 && r.bottom > 0 &&
           r.right > 0 && r.top < innerHeight + 250;
  };
  // Documented exceptions (see docs/design-system/buttons.md):
  //  * .nav-subgroup-label: full-width sidebar navigation label
  //  * active sliding-pill tabs: surface is the green slider behind them
  const exception = (el) => el.matches('.nav-subgroup-label') ||
    (el.getAttribute('role') === 'tab' && el.getAttribute('aria-selected') === 'true' &&
     (el.parentElement.classList.contains('ngis-has-slider') ||
      el.parentElement.hasAttribute('data-ngis-sliding-tabs') ||
      el.classList.contains('sa-tab-btn')));
  return Array.from(document.querySelectorAll('button, [role="button"], a.btn, a.button, input[type="button"], input[type="submit"]'))
    .filter(isVisible).map((el, i) => {
      el.setAttribute('data-ngis-btn-audit', String(i));
      const s = getComputedStyle(el); const r = el.getBoundingClientRect();
      let radiusPx = 0;
      try { radiusPx = parseFloat(s.borderRadius.split(' ')[0]); } catch (e) {}
      const circular = /50%|9999px|999px/.test(s.borderRadius) ||
                       (radiusPx >= Math.min(r.width, r.height) / 2 - 0.5);
      return {i, cls: (el.className || '').toString(), text: (el.textContent || el.value || '').trim().slice(0, 40),
              bg: s.backgroundColor, image: s.backgroundImage, radius: s.borderRadius,
              circular, h: Math.round(r.height), w: Math.round(r.width),
              unfilled: s.backgroundColor === 'rgba(0, 0, 0, 0)' && s.backgroundImage === 'none',
              exception: exception(el), transition: s.transition.slice(0, 100)};
    });
}"""

HOVER = """(i) => {
  const el = document.querySelector('[data-ngis-btn-audit="' + i + '"]');
  if (!el) return null;
  const s = getComputedStyle(el);
  const p = (w) => { const v = getComputedStyle(el, w); return {content: v.content,
    bg: v.backgroundColor, image: v.backgroundImage, radius: v.borderRadius}; };
  return {bg: s.backgroundColor, radius: s.borderRadius, image: s.backgroundImage,
          transform: s.transform, shadow: s.boxShadow, before: p('::before'), after: p('::after')};
}"""

STATE_PROBE = """() => {
  const a = document.createElement('button');
  a.className = 'btn btn-compact'; a.textContent = 'Disabled probe'; a.disabled = true;
  const b = document.createElement('button');
  b.className = 'btn btn-compact'; b.textContent = 'Loading probe';
  b.setAttribute('aria-busy', 'true');
  document.body.appendChild(a); document.body.appendChild(b);
  const read = (el) => { const s = getComputedStyle(el); return {
    bg: s.backgroundColor, color: s.color, cursor: s.cursor,
    pointerEvents: s.pointerEvents, radius: s.borderRadius, image: s.backgroundImage}; };
  const out = {disabled: read(a), loading: read(b)};
  a.remove(); b.remove();
  return out;
}"""


def main():
    passed, failures, errors = 0, [], []

    def check(name, cond, detail=""):
        nonlocal passed
        if cond:
            passed += 1
        else:
            failures.append(name + (": " + str(detail)[:300] if detail else ""))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script("""() => {
          localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
          localStorage.setItem('ngis_demo_mode', '0');
          localStorage.setItem('ngis_user', JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));
        }""")
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        totals = {"buttons": 0, "unfilled": 0, "circular": 0, "gradients": 0,
                  "exceptions": 0, "hoverShapeChanges": 0, "hoverOverlays": 0,
                  "hoverShapeExamples": [], "hoverOverlayExamples": []}

        for portal, path in PAGES:
            try:
                page.goto(BASE + path, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(600)
                buttons = page.evaluate(AUDIT)
                unfilled = [b for b in buttons if b["unfilled"] and not b["exception"]]
                circles = [b for b in buttons if b["circular"]]
                grads = [b for b in buttons if "gradient" in b["image"]]
                loaded = page.evaluate("() => !!document.querySelector('link[href*=\"ngis-buttons.css\"]') || [...document.styleSheets].some(s => {try{return [...s.cssRules].some(r => r.href && r.href.includes('ngis-buttons.css'))}catch(e){return false}})")
                check(f"[{portal}] {path.rsplit('/',1)[-1]} loads the shared button system", loaded)
                check(f"[{portal}] {path.rsplit('/',1)[-1]} has no unfilled action buttons", not unfilled, unfilled[:4])
                check(f"[{portal}] {path.rsplit('/',1)[-1]} has no circular/pill buttons", not circles, circles[:4])
                check(f"[{portal}] {path.rsplit('/',1)[-1]} has no gradient buttons", not grads, grads[:4])
                totals["buttons"] += len(buttons)
                totals["unfilled"] += len(unfilled)
                totals["circular"] += len(circles)
                totals["gradients"] += len(grads)
                totals["exceptions"] += sum(1 for b in buttons if b["exception"] and b["unfilled"])

                # Real hover: shape must be preserved, no circular pseudo overlay.
                sample = [b for b in buttons if b["i"] < 40][:8]
                for b in sample:
                    try:
                        loc = page.locator('[data-ngis-btn-audit="%d"]' % b["i"])
                        loc.hover(force=True, timeout=1200)
                        page.wait_for_timeout(240)
                        after = page.evaluate(HOVER, b["i"])
                        page.mouse.move(1, 1)
                        if not after:
                            continue
                        shape_changed = after["transform"] not in ("none", "matrix(1, 0, 0, 1, 0, 0)")
                        overlay = any(
                            ("50%" in after[w]["radius"] or "999" in after[w]["radius"])
                            and after[w]["bg"] not in ("rgba(0, 0, 0, 0)", "transparent")
                            and after[w]["content"] not in ("none", "")
                            for w in ("before", "after"))
                        if shape_changed:
                            totals["hoverShapeChanges"] += 1
                            totals["hoverShapeExamples"].append((portal, b["cls"][:60], after["transform"]))
                        if overlay:
                            totals["hoverOverlays"] += 1
                            totals["hoverOverlayExamples"].append((portal, b["cls"][:60]))
                    except Exception:
                        pass

                # Desktop before/after evidence for the three reference portals.
                # Uses the same 1440x900 viewport and auth context as
                # scratch/audit_buttons.py --shots (the "before-" captures).
                if "--shots" in sys.argv and path in (
                        "/pages/teacher/teacher-exams.html",
                        "/pages/student/student.html",
                        "/pages/admin/admin.html"):
                    os.makedirs(SHOTS, exist_ok=True)
                    page.mouse.move(1, 1)
                    page.wait_for_timeout(120)
                    page.screenshot(path=os.path.join(
                        SHOTS, "after-" + portal + path.rsplit("/", 1)[-1] + ".png"))
            except Exception as exc:
                check(f"[{portal}] {path} loaded", False, str(exc)[:200])

        check("no hover shape changes across sampled buttons", totals["hoverShapeChanges"] == 0,
              totals["hoverShapeExamples"][:8])
        check("no colored circular pseudo overlays on hover", totals["hoverOverlays"] == 0,
              totals["hoverOverlays"])

        # Keyboard focus indicator on a real button
        page.goto(BASE + "/pages/teacher/teacher-exams.html", wait_until="domcontentloaded")
        page.wait_for_timeout(600)
        focus_ok = False
        for _ in range(8):
            page.keyboard.press("Tab")
            state = page.evaluate("""() => {const e=document.activeElement; if(!e||e.tagName!=='BUTTON')return null;
              const s=getComputedStyle(e); return {cls:e.className, outline:s.outlineWidth, style:s.outlineStyle, color:s.outlineColor};}""")
            if state and state["style"] != "none" and float(state["outline"].replace("px", "") or 0) >= 2:
                focus_ok = True
                break
        check("keyboard focus shows a visible outline on a button", focus_ok)

        # Disabled and loading keep a filled background / block duplicate submits
        states = page.evaluate(STATE_PROBE)
        check("disabled button has distinguishable filled surface",
              states["disabled"]["bg"] not in ("rgba(0, 0, 0, 0)", "transparent")
              and states["disabled"]["pointerEvents"] == "none", states["disabled"])
        check("loading button keeps its filled background",
              states["loading"]["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), states["loading"])

        # Functional smoke: the normalized chrome controls still work
        page.locator(".ngis-nav-notif-btn").first.click(force=True)
        page.wait_for_timeout(250)
        check("notification icon button still opens its panel",
              page.evaluate("""() => !!document.querySelector('.hpd-panel.is-open, .hpd-panel.show, #hpdPanel.is-open, .ngis-notif-panel.is-open, .hpd-panel:not(.hidden)')"""))
        page.keyboard.press("Escape")
        page.locator("#exedBackBtn") if False else None
        page.locator(".tp-btn-primary").filter(has_text="Create Notice").first.click(force=True)
        page.wait_for_timeout(300)
        check("filled primary Create Notice still opens the editor",
              page.evaluate("""() => {const e=document.getElementById('examEditorPanel');
                return !!e && (e.classList.contains('panel-open') || !e.classList.contains('hidden'));}"""))
        page.keyboard.press("Escape")

        # Responsive geometry across the required viewport matrix
        for portal, path in [("teacher", "/pages/teacher/teacher-exams.html"),
                             ("student", "/pages/student/student.html"),
                             ("admin", "/pages/admin/admin.html")]:
            page.goto(BASE + path, wait_until="domcontentloaded")
            page.wait_for_timeout(550)
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(90)
                geo = page.evaluate("""() => {
                  const els = [...document.querySelectorAll('button')].filter(e => {
                    const r=e.getBoundingClientRect(), s=getComputedStyle(e);
                    return r.width>0 && r.height>0 && s.display!=='none' && s.visibility!=='hidden';
                  });
                  const clipped = els.filter(e => e.scrollWidth > e.clientWidth + 2 &&
                    getComputedStyle(e).overflow !== 'visible' && e.clientWidth > 0).length;
                  const tiny = els.filter(e => {const r=e.getBoundingClientRect();
                    return innerWidth <= 430 && (r.width < 22 || r.height < 22);}).length;
                  return {overflow: document.documentElement.scrollWidth > innerWidth + 1,
                          clipped, tiny, count: els.length};
                }""")
                check(f"[{portal}] {w}px no horizontal overflow", not geo["overflow"], geo)
                check(f"[{portal}] {w}px no clipped button text", geo["clipped"] == 0, geo)
                check(f"[{portal}] {w}px touch targets preserved", geo["tiny"] == 0, geo)
            if "--shots" in sys.argv:
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(200)
                os.makedirs(SHOTS, exist_ok=True)
                page.screenshot(path=os.path.join(SHOTS, "after-mobile-" + portal + ".png"))

        check("no unhandled browser errors", not errors, errors[:4])
        ctx.close()
        browser.close()

    print(json.dumps({"passed": passed, "failed": len(failures), "failures": failures,
                      "totals": totals, "pageErrors": errors[:5]}, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
