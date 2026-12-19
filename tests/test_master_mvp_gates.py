"""
NGIS Master MVP — Automated Regression Suite (WP1-WP6)
Verifies all 6 work packages across the Section 5 width matrix:
  320, 375, 390, 430, 768, 1024, 1280, 1440, 1920 px
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
WIDTHS = [
    (320, 568),
    (375, 812),
    (390, 844),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
]

STUDENT = {"id": "STD-001", "role": "student", "firstName": "Seila", "lastName": "Chan", "fullName": "Seila Chan"}
TEACHER = {"id": "TCH-001", "role": "teacher", "firstName": "Dr. Sarah", "lastName": "Jenkins", "fullName": "Dr. Sarah Jenkins"}


class Runner:
    def __init__(self):
        self.passed = 0
        self.failures = []

    def check(self, cond, label, detail=""):
        if cond:
            self.passed += 1
        else:
            self.failures.append(f"{label}" + (f" ({detail})" if detail else ""))


def seed(ctx, user):
    ctx.add_init_script(
        f"""
        localStorage.setItem('ngis_demo_mode', '1');
        localStorage.setItem('ngis_token', 'demo-token');
        localStorage.setItem('ngis_user', JSON.stringify({json.dumps(user)}));
        localStorage.setItem('user', JSON.stringify({json.dumps(user)}));
        localStorage.setItem('ngis_role', '{user["role"]}');
        localStorage.setItem('role', '{user["role"]}');
        """
    )


def run():
    r = Runner()
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ── WP5 + Width Matrix: Student Dashboard Welcome (NO card container) ─
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        seed(ctx, STUDENT)
        page = ctx.new_page()
        page.goto(f"{BASE}/pages/student/student.html", wait_until="networkidle")
        page.wait_for_timeout(600)

        w_diag = page.evaluate("""() => {
            const hb = document.querySelector('.workspace-hero-body');
            const st = hb ? getComputedStyle(hb) : null;
            const grade = document.querySelector('#workspaceHeroSub .ngis-sc-grade');
            const oc = document.querySelector('#workspaceHeroSub .ngis-oc-toggle');
            return {
                bg: st?.backgroundColor,
                borderTopWidth: st?.borderTopWidth,
                borderRadius: st?.borderTopLeftRadius,
                boxShadow: st?.boxShadow,
                gradeRadius: grade ? parseFloat(getComputedStyle(grade).borderTopLeftRadius) : 0,
                ocRadius: oc ? parseFloat(getComputedStyle(oc).borderTopLeftRadius) : 0
            };
        }""")
        r.check(
            w_diag["bg"] == "rgba(0, 0, 0, 0)"
            and w_diag["borderTopWidth"] == "0px"
            and w_diag["borderRadius"] == "0px"
            and w_diag["boxShadow"] == "none",
            "WP5: Student Dashboard welcome section has NO card container styling",
            w_diag,
        )
        r.check(w_diag["gradeRadius"] >= 10 and w_diag["ocRadius"] >= 8,
                "WP5: Main Class badge & Other Classes trigger keep rounded styling", w_diag)

        # Capture visual proof of seamless Student Dashboard welcome section
        hero_box = page.locator("#workspaceHero").bounding_box()
        if hero_box:
            page.screenshot(
                path=r"C:\Users\oudom\.gemini\antigravity\brain\32894198-f09a-4fb8-8cc8-5ea2645259f3\scratch\wp5_student_welcome_nocard.png",
                clip={"x": 0, "y": 0, "width": 1440, "height": int(hero_box["y"] + hero_box["height"] + 90)},
            )

        for vw, vh in WIDTHS:
            page.set_viewport_size({"width": vw, "height": vh})
            page.wait_for_timeout(100)
            ov = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
            r.check(not ov, f"WP5 student.html {vw}x{vh}: zero horizontal overflow")
        ctx.close()

        # ── WP3: Teacher Timetable structure + container-aware switch ────────
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        seed(ctx, TEACHER)
        page = ctx.new_page()
        page.goto(f"{BASE}/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        page.wait_for_timeout(700)

        t_wide = page.evaluate("""() => {
            const desk = document.querySelector('.ttw-desktop');
            const mob = document.querySelector('.ttw-mobile');
            return {
                deskVisible: desk ? getComputedStyle(desk).display !== 'none' : false,
                mobVisible: mob ? getComputedStyle(mob).display !== 'none' : false,
                dayHeaders: document.querySelectorAll('.ttw-head').length,
                timeCells: document.querySelectorAll('.ttw-time').length,
                breaks: document.querySelectorAll('.ttw-break').length,
                emptyCells: document.querySelectorAll('.ttw-empty').length
            };
        }""")
        r.check(t_wide["deskVisible"] and not t_wide["mobVisible"],
                "WP3: Desktop 1440px shows weekly timetable grid", t_wide)
        r.check(t_wide["dayHeaders"] >= 6 and t_wide["timeCells"] >= 6 and t_wide["breaks"] >= 1,
                "WP3: Full timetable structure (days, time col, breaks/lunch) always renders", t_wide)

        for vw, vh in WIDTHS:
            page.set_viewport_size({"width": vw, "height": vh})
            page.wait_for_timeout(120)
            d = page.evaluate("""() => {
                const desk = document.querySelector('.ttw-desktop');
                const mob = document.querySelector('.ttw-mobile');
                return {
                    ov: document.documentElement.scrollWidth > window.innerWidth + 1,
                    deskVis: desk ? getComputedStyle(desk).display !== 'none' : false,
                    mobVis: mob ? getComputedStyle(mob).display !== 'none' : false
                };
            }""")
            r.check(not d["ov"], f"WP3 teacher-calendar {vw}x{vh}: zero horizontal overflow")
            if vw <= 430:
                r.check(d["mobVis"] and not d["deskVis"], f"WP3 teacher-calendar {vw}x{vh}: native daily layout active", d)
            elif vw >= 1280:
                r.check(d["deskVis"] and not d["mobVis"], f"WP3 teacher-calendar {vw}x{vh}: weekly grid active", d)
        ctx.close()

        # ── WP4: Student Notebook aria-current, zero truncation, single-row toolbar
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        seed(ctx, STUDENT)
        page = ctx.new_page()
        page.goto(f"{BASE}/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(600)
        nb = page.evaluate("""() => {
            const active = document.querySelector('[data-nb-view].active');
            const filters = [...document.querySelectorAll('#nbDesktopFilters .ngis-dd-value')];
            return {
                hasAriaCurrent: active?.getAttribute('aria-current') === 'page',
                anyTruncated: filters.some(v => v.scrollWidth > v.clientWidth + 1),
                sortText: document.querySelector('#nbDesktopFilters .ngis-dd:last-child .ngis-dd-value')?.textContent?.trim()
            };
        }""")
        r.check(nb["hasAriaCurrent"], "WP4: Active notebook nav item sets aria-current='page'", nb)
        r.check(not nb["anyTruncated"] and nb["sortText"] == "Sort: Newest",
                "WP1/WP4: Filter bar zero truncation & crisp 'Sort: Newest'", nb)
        ctx.close()

        # ── WP2: Student Calendar header + zero overflow at all 9 widths ─────
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        seed(ctx, STUDENT)
        page = ctx.new_page()
        page.goto(f"{BASE}/pages/student/student-calendar.html", wait_until="networkidle")
        page.wait_for_timeout(550)
        for vw, vh in WIDTHS:
            page.set_viewport_size({"width": vw, "height": vh})
            page.wait_for_timeout(100)
            ov = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
            r.check(not ov, f"WP2 student-calendar {vw}x{vh}: zero horizontal overflow")
        ctx.close()

        # ── Reduced motion check ─────────────────────────────────────────────
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        seed(ctx, TEACHER)
        page = ctx.new_page()
        page.goto(f"{BASE}/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        page.wait_for_timeout(500)
        rm = page.evaluate("""() => {
            const chip = document.querySelector('.ttw-day-chip');
            return chip ? getComputedStyle(chip).transitionDuration : '';
        }""")
        r.check(rm == "0s", "WP6: Reduced-motion disables transitions cleanly", rm)
        ctx.close()

        browser.close()

    out = {"passed": r.passed, "failed": len(r.failures), "failures": r.failures}
    print(json.dumps(out, indent=2))
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    run()
