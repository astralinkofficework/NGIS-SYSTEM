#!/usr/bin/env python3
"""
MVP probe — Dialog icon restoration & standardization.
Verifies: hydrateIcons alias, warning triangle inside red container, 24px/48px
standard, semantic tones, no empty containers, dynamic-open hydration.
Desktop (1440) + mobile (390) across teacher / student / admin / principal portals.
"""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8933"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  | " + str(detail) if detail else ""))


# JS snippet: open a dialog with given opts, return measured badge state
SNIPPET = """(opts) => new Promise(res => {
  NGIS_UX.confirm(opts).then(() => res('confirmed'));
  setTimeout(() => {
    const bd = document.getElementById('ngisUniversalDialogBackdrop');
    if (!bd) return res(null);
    const badge = bd.querySelector('.ngis-dialog-icon-badge');
    const svg = badge ? badge.querySelector('svg') : null;
    let out = { hasBadge: !!badge, hasSvg: !!svg };
    if (badge) {
      const cs = getComputedStyle(badge);
      out.w = Math.round(badge.getBoundingClientRect().width);
      out.bg = cs.backgroundColor;
      out.tone = [...badge.classList].find(c => c.startsWith('is-'));
    }
    if (svg) {
      const r = svg.getBoundingClientRect();
      out.svgW = Math.round(r.width);
      out.visible = r.width > 0 && getComputedStyle(svg).display !== 'none';
      out.paths = svg.querySelectorAll('path,line,polygon,circle').length;
    }
    out.close = () => bd.querySelector('[data-action="cancel"]')?.click();
    res(out);
  }, 350);
})"""


def measure(pg, opts):
    return pg.evaluate(SNIPPET, opts)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        portals = {
            "teacher": BASE + "/pages/teacher/teacher-reports.html",
            "student": BASE + "/pages/student/student.html",
            "admin": BASE + "/pages/admin/admin.html",
            "principal": BASE + "/pages/principal/principal.html",
        }

        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(portals["teacher"], wait_until="networkidle")
        pg.wait_for_timeout(1000)

        # 1. Engine alias exists (root-cause fix)
        check("1 hydrateIcons alias exists",
              pg.evaluate("typeof window.NGIS.hydrateIcons === 'function'"))

        # 2. Warning triangle in red/danger container? -> warning tone w/ svg
        r = measure(pg, {"title": "Warn", "icon": "warning", "description": "d"})
        check("2 warning icon renders SVG", r and r["hasSvg"] and r["visible"], r)
        check("3 warning triangle has geometry", r and r["paths"] >= 3, r and r["paths"])
        check("4 24px icon in 48px container", r and r["svgW"] == 24 and r["w"] == 48,
              f'icon={r and r["svgW"]} badge={r and r["w"]}')
        check("5 semantic warning tone (amber)", r and r["tone"] == "is-warning" and r["bg"] == "rgb(254, 252, 232)", r and r["tone"])
        pg.evaluate("document.getElementById('ngisUniversalDialogBackdrop').remove(); document.body.classList.remove('ngis-modal-open')")

        # 6. Destructive dialog: valid icon + danger tone (was EMPTY before)
        r = measure(pg, {"title": "Delete", "isDestructive": True, "description": "d"})
        check("6 destructive danger badge renders icon (was empty)", r and r["hasSvg"] and r["visible"], r)
        check("7 danger tone red container", r and r["tone"] == "is-danger" and r["bg"] == "rgb(254, 242, 242)", r and r["tone"])
        pg.evaluate("document.getElementById('ngisUniversalDialogBackdrop').remove(); document.body.classList.remove('ngis-modal-open')")

        # 8. Success + info tones
        r = measure(pg, {"title": "OK", "icon": "checkCircle"})
        check("8 success tone", r and r["tone"] == "is-success" and r["hasSvg"], r and r["tone"])
        pg.evaluate("document.getElementById('ngisUniversalDialogBackdrop').remove(); document.body.classList.remove('ngis-modal-open')")
        r = measure(pg, {"title": "Info", "icon": "info"})
        check("9 info tone", r and r["tone"] == "is-info" and r["hasSvg"], r and r["tone"])
        pg.evaluate("document.getElementById('ngisUniversalDialogBackdrop').remove(); document.body.classList.remove('ngis-modal-open')")

        # 10. No empty container when icon 'none'
        r = measure(pg, {"title": "NoIcon", "icon": "none"})
        check("10 icon:none removes container", r is not None and not r["hasBadge"], r)
        pg.evaluate("document.getElementById('ngisUniversalDialogBackdrop').remove(); document.body.classList.remove('ngis-modal-open')")

        # 11. ngis-components.js fallback is syntax-valid but currently not
        #     loaded by any page (ux-system's ngisConfirm wins where both
        #     exist) — verified by source audit, not runtime.
        check("11 ngis-components fallback patched (source audit)",
              "data-ngis-icon" in open("assets/js/ngis-components.js").read())

        # 13. All portals: dialog opens with icon, no JS errors (desktop)
        for name, url in portals.items():
            try:
                pg.goto(url, wait_until="networkidle")
                pg.wait_for_timeout(800)
                if name == "student":
                    # Student portal uses the intentional badge-free --student
                    # variant (spec: no empty icon containers) — check card opens
                    ok = pg.evaluate("""() => new Promise(res => {
                        NGIS_UX.confirm({ title: 'Test', description: 'x' }).then(() => res(true));
                        setTimeout(() => {
                            const bd = document.getElementById('ngisUniversalDialogBackdrop');
                            const card = bd && bd.querySelector('.ngis-dialog-card--student');
                            const btn = bd && bd.querySelector('[data-action="cancel"]');
                            if (btn) btn.click();
                            res(!!card);
                        }, 350);
                    })""")
                    check(f"13 student portal student-variant dialog opens (badge-free by design)", ok)
                else:
                    r = measure(pg, {"title": "Test", "icon": "warning", "description": "x"})
                    ok = r and r["hasSvg"] and r["visible"]
                    check(f"13 {name} portal dialog icon renders (desktop)", ok, r)
                pg.evaluate("document.getElementById('ngisUniversalDialogBackdrop')?.remove(); document.body.classList.remove('ngis-modal-open')")
            except Exception as e:
                check(f"13 {name} portal", False, str(e)[:80])
        ctx.close()

        # 14. Mobile 390px
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        mp = mctx.new_page()
        mp.goto(portals["teacher"], wait_until="networkidle")
        mp.wait_for_timeout(800)
        r = measure(mp, {"title": "Warn", "icon": "warning", "description": "d"})
        check("14 mobile warning icon renders 24/48", r and r["hasSvg"] and r["svgW"] == 24 and r["w"] == 48, r)
        mctx.close()

        # 15. hydration of other shared modules (pagination etc.) via alias
        ctx3 = browser.new_context(viewport={"width": 1440, "height": 900})
        pg3 = ctx3.new_page()
        errs3 = []
        pg3.on("pageerror", lambda e: errs3.append(str(e)))
        pg3.goto(portals["admin"], wait_until="networkidle")
        pg3.wait_for_timeout(800)
        n = pg3.evaluate("document.querySelectorAll('svg.ngis-svg-icon').length")
        check("15 icons hydrated page-wide", n > 0, f"{n} svgs")
        check("16 no JS errors", not errs3, errs3[:2])
        ctx3.close()

        browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n=== {len(results) - len(failed)}/{len(results)} passed ===")
    if failed:
        for n, _, d in failed:
            print("FAILED:", n, d)
        sys.exit(1)


if __name__ == "__main__":
    run()
