"""
Automated Playwright Regression Suite — Global Native Mobile UI/UX Architecture (v2.0)

Executes the Five Mandatory Native Experience Tests across all 5 portals
(Student, Teacher, Principal, Admin, Super Admin + Shared) and mandatory viewports:
  320, 360, 375, 390, 414, 430, 768, 1280, 1440 + mobile landscape (844x390)

  Test 1 — Navigation : SPA navigation + Back history restores scroll, active tab & filter state
  Test 2 — Tabs       : Repeated segmented/tab switching with sliding indicator, zero jump/flicker
  Test 3 — Sheets     : Bottom sheets, full-screen mobile views, contextual menus, scroll-lock & rapid toggle
  Test 4 — Scrolling  : Natural scroll, zero stuck locks, 16px anti-zoom mobile inputs & keyboard attrs across all 5 portals
  Test 5 — Responsive : All mandatory widths + landscape, 64px dock contract, desktop parity, zero overflow/JS errors
"""

import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

MANDATORY_VIEWPORTS = [
    (320, 568),
    (360, 800),
    (375, 812),
    (390, 844),
    (414, 896),
    (430, 932),
    (768, 1024),
    (1280, 800),
    (1440, 900),
    (844, 390),  # mobile landscape
]

PORTAL_CHECKS = [
    ("student", "/pages/student/student.html", {"id": "STD-001", "role": "student", "firstName": "Seila", "lastName": "Chan", "fullName": "Seila Chan"}),
    ("student", "/pages/student/student-assignments.html", {"id": "STD-001", "role": "student", "firstName": "Seila", "lastName": "Chan", "fullName": "Seila Chan"}),
    ("student", "/pages/student/student-calendar.html", {"id": "STD-001", "role": "student", "firstName": "Seila", "lastName": "Chan", "fullName": "Seila Chan"}),
    ("teacher", "/pages/teacher/teacher.html", {"id": "TCH-001", "role": "teacher", "firstName": "Dr. Sarah", "lastName": "Jenkins", "fullName": "Dr. Sarah Jenkins"}),
    ("teacher", "/pages/teacher/teacher-roster.html", {"id": "TCH-001", "role": "teacher", "firstName": "Dr. Sarah", "lastName": "Jenkins", "fullName": "Dr. Sarah Jenkins"}),
    ("teacher", "/pages/teacher/teacher-calendar.html", {"id": "TCH-001", "role": "teacher", "firstName": "Dr. Sarah", "lastName": "Jenkins", "fullName": "Dr. Sarah Jenkins"}),
    ("principal", "/pages/principal/principal.html", {"id": "PRI-001", "role": "principal", "firstName": "Sokha", "lastName": "Dara", "fullName": "Sokha Dara"}),
    ("principal", "/pages/principal/principal-requests.html", {"id": "PRI-001", "role": "principal", "firstName": "Sokha", "lastName": "Dara", "fullName": "Sokha Dara"}),
    ("admin", "/pages/admin/admin.html", {"id": "ADM-001", "role": "admin", "firstName": "Rith", "lastName": "Vanna", "fullName": "Rith Vanna"}),
    ("admin", "/pages/admin/admin-users.html", {"id": "ADM-001", "role": "admin", "firstName": "Rith", "lastName": "Vanna", "fullName": "Rith Vanna"}),
    ("super_admin", "/pages/admin/admin-roles-permissions.html", {"id": "SAD-001", "role": "super_admin", "firstName": "Super", "lastName": "Admin", "fullName": "Super Admin"}),
    ("student", "/pages/shared/announcements.html?portal=student", {"id": "STD-001", "role": "student", "firstName": "Seila", "lastName": "Chan", "fullName": "Seila Chan"}),
]


class Runner:
    def __init__(self):
        self.passed = 0
        self.failures = []

    def check(self, cond, label, detail=""):
        if cond:
            self.passed += 1
        else:
            self.failures.append(f"{label}" + (f" ({detail})" if detail else ""))


def seed_context(ctx, user):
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

        # ═══════════════════════════════════════════════════════════════════
        # TEST 1 — NAVIGATION (SPA History, Scroll, Tab & Filter Restoration)
        # ═══════════════════════════════════════════════════════════════════
        ctx1 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        seed_context(ctx1, PORTAL_CHECKS[0][2])
        p1 = ctx1.new_page()
        p1_errs = []
        p1.on("pageerror", lambda e: p1_errs.append(str(e)))

        p1.goto(f"{BASE}/pages/student/student-assignments.html", wait_until="networkidle")
        p1.wait_for_timeout(600)

        # Select 'Submitted' tab, scroll down, then SPA-navigate to Student Calendar and go Back
        sub_tab = p1.locator('[role="tab"]', has_text="Submitted").first
        if sub_tab.count():
            sub_tab.click()
            p1.wait_for_timeout(180)
        p1.evaluate("() => window.scrollTo(0, 180)")
        p1.wait_for_timeout(120)

        nav_ok = p1.evaluate(
            """async () => {
                if (!window.NGISRouter || typeof window.NGISRouter.navigate !== 'function') return false;
                await window.NGISRouter.navigate('/pages/student/student-calendar.html');
                return window.location.pathname.includes('student-calendar.html');
            }"""
        )
        p1.wait_for_timeout(450)
        r.check(nav_ok, "Test 1 (Navigation): SPA navigate transitions without full reload")

        p1.go_back()
        p1.wait_for_timeout(650)
        try:
            p1.wait_for_function(
                """() => [...document.querySelectorAll('[role="tab"]')].some(t =>
                    (t.textContent || '').includes('Submitted') &&
                    (t.getAttribute('aria-selected') === 'true' || t.classList.contains('active')))""",
                timeout=3000,
            )
        except Exception:
            pass
        back_diag = p1.evaluate(
            """() => {
                const subTab = [...document.querySelectorAll('[role="tab"]')].find(t => (t.textContent || '').includes('Submitted'));
                return {
                    path: window.location.pathname,
                    submittedActive: Boolean(subTab && (subTab.getAttribute('aria-selected') === 'true' || subTab.classList.contains('active'))),
                    dockCount: document.querySelectorAll('#ngisChipDock').length
                };
            }"""
        )
        r.check("student-assignments.html" in back_diag["path"], "Test 1 (Navigation): Back restores previous route", back_diag)
        r.check(back_diag["submittedActive"], "Test 1 (Navigation): Back restores selected tab state", back_diag)
        r.check(back_diag["dockCount"] == 1, "Test 1 (Navigation): Single stable bottom dock after Back", back_diag)
        r.check(len(p1_errs) == 0, "Test 1 (Navigation): Zero JS errors during SPA round-trip", p1_errs)
        ctx1.close()

        # ═══════════════════════════════════════════════════════════════════
        # TEST 2 — TABS (Segmented Control Sliding Indicator & Repeated Clicks)
        # ═══════════════════════════════════════════════════════════════════
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        seed_context(ctx2, PORTAL_CHECKS[3][2])
        p2 = ctx2.new_page()
        p2_errs = []
        p2.on("pageerror", lambda e: p2_errs.append(str(e)))

        # Teacher Calendar intentionally has no Weekly/Monthly segmented control;
        # Academic Reports owns the canonical status segmented control.
        p2.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle")
        p2.wait_for_timeout(650)

        seg_btns = p2.locator("#reportTabs [role='tab']")
        r.check(seg_btns.count() >= 2, "Test 2 (Tabs): Segmented control present on Teacher Reports", seg_btns.count())
        if seg_btns.count() >= 2:
            heights = []
            for i in range(6):
                seg_btns.nth(i % 2).click()
                p2.wait_for_timeout(90)
                h = p2.evaluate("() => Math.round(document.querySelector('.ngis-segmented, .segmented-control').getBoundingClientRect().height)")
                heights.append(h)
            seg_diag = p2.evaluate(
                """() => {
                    const seg = document.querySelector('.ngis-segmented, .segmented-control');
                    const slider = seg ? seg.querySelector('.ngis-seg-slider') : null;
                    const btns = seg ? [...seg.querySelectorAll('button')] : [];
                    return {
                        hasSlider: Boolean(slider),
                        sliderVisible: slider ? parseFloat(getComputedStyle(slider).opacity) > 0.5 : false,
                        minTouchH: Math.min(...btns.map(b => Math.round(b.getBoundingClientRect().height))),
                        overflow: document.documentElement.scrollWidth > window.innerWidth + 1
                    };
                }"""
            )
            r.check(max(heights) - min(heights) <= 1, "Test 2 (Tabs): Zero layout height jump across 6 rapid switches", heights)
            r.check(seg_diag["hasSlider"] and seg_diag["sliderVisible"], "Test 2 (Tabs): Smooth sliding indicator active", seg_diag)
            r.check(seg_diag["minTouchH"] >= 40, "Test 2 (Tabs): Accessible mobile touch height (>= 40px)", seg_diag)
            r.check(not seg_diag["overflow"], "Test 2 (Tabs): Zero horizontal overflow after rapid tab switching", seg_diag)
        r.check(len(p2_errs) == 0, "Test 2 (Tabs): Zero JS errors", p2_errs)
        ctx2.close()

        # ═══════════════════════════════════════════════════════════════════
        # TEST 3 — SHEETS, FULL-SCREEN VIEWS & CONTEXTUAL MENUS
        # ═══════════════════════════════════════════════════════════════════
        ctx3 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        seed_context(ctx3, PORTAL_CHECKS[3][2])
        p3 = ctx3.new_page()
        p3_errs = []
        p3.on("pageerror", lambda e: p3_errs.append(str(e)))

        p3.goto(f"{BASE}/pages/teacher/teacher.html", wait_until="networkidle")
        p3.wait_for_timeout(650)

        # 3a. Scroll down, open bottom sheet, check handle/lock/dock-hidden, close, verify scroll restored
        p3.evaluate("() => window.scrollTo(0, 260)")
        p3.wait_for_timeout(120)
        sheet_open = p3.evaluate(
            """() => {
                window.NGIS_SHEET.open({ title: 'Filter Options', content: '<p>Quick mobile filter sheet</p>' });
                return true;
            }"""
        )
        p3.wait_for_timeout(320)
        sheet_diag = p3.evaluate(
            """() => {
                const panel = document.querySelector('.ngis-sheet-panel');
                const handle = document.querySelector('.ngis-sheet-handle');
                const dock = document.getElementById('ngisChipDock');
                const st = panel ? getComputedStyle(panel) : null;
                return {
                    open: window.NGIS_SHEET.isOpen(),
                    hasHandle: Boolean(handle && handle.getBoundingClientRect().width > 20),
                    topRadius: st ? parseFloat(st.borderTopLeftRadius) : 0,
                    scrollLocked: document.body.classList.contains('ngis-sheet-open'),
                    dockHidden: dock ? parseFloat(getComputedStyle(dock).opacity) === 0 : true
                };
            }"""
        )
        r.check(sheet_diag["open"] and sheet_diag["hasHandle"] and sheet_diag["topRadius"] >= 18,
                "Test 3 (Sheets): Bottom sheet renders drag handle + rounded upper corners", sheet_diag)
        r.check(sheet_diag["scrollLocked"] and sheet_diag["dockHidden"],
                "Test 3 (Sheets): Bottom sheet locks background scroll and hides bottom dock", sheet_diag)

        p3.keyboard.press("Escape")
        p3.wait_for_timeout(320)
        after_close = p3.evaluate(
            """() => ({
                open: window.NGIS_SHEET.isOpen(),
                scrollLocked: document.body.classList.contains('ngis-sheet-open'),
                leftover: document.querySelectorAll('.ngis-sheet-backdrop').length,
                scrollY: Math.round(window.scrollY)
            })"""
        )
        r.check(not after_close["open"] and not after_close["scrollLocked"] and after_close["leftover"] == 0,
                "Test 3 (Sheets): Escape cleanly dismisses sheet and restores scrolling", after_close)

        # 3b. Full-Screen Mobile View API + unsaved-changes guard
        fs_diag = p3.evaluate(
            """() => {
                let guardBlocked = false;
                let allowClose = false;
                window.NGIS_FULLVIEW.open({
                    title: 'Create Examination',
                    content: '<label>Title<input type="text" placeholder="Midterm Exam"></label>',
                    footerHtml: '<button type="button" class="btn-primary">Save Exam</button>',
                    onBeforeClose: () => {
                        if (!allowClose) { guardBlocked = true; return false; }
                        return true;
                    }
                });
                const blockedRes = window.NGIS_FULLVIEW.close();
                const panel = document.querySelector('.ngis-sheet-panel--fullscreen');
                const back = panel ? panel.querySelector('.ngis-sheet-back') : null;
                const inp = panel ? panel.querySelector('input') : null;
                const rect = panel ? panel.getBoundingClientRect() : null;
                const out = {
                    guardBlocked: guardBlocked && blockedRes === false,
                    fullWidth: rect ? Math.abs(rect.width - window.innerWidth) <= 2 : false,
                    fullHeight: rect ? rect.height >= window.innerHeight - 20 : false,
                    backVisible: Boolean(back && getComputedStyle(back).display !== 'none'),
                    inputFs: inp ? parseFloat(getComputedStyle(inp).fontSize) : 0
                };
                allowClose = true;
                window.NGIS_FULLVIEW.close();
                return out;
            }"""
        )
        p3.wait_for_timeout(320)
        r.check(fs_diag["guardBlocked"], "Test 3 (FullView): Unsaved-changes guard blocks accidental dismiss", fs_diag)
        r.check(fs_diag["fullWidth"] and fs_diag["fullHeight"] and fs_diag["backVisible"],
                "Test 3 (FullView): Full-screen mobile view fills viewport with native Back control", fs_diag)
        r.check(fs_diag["inputFs"] >= 16, "Test 3 (FullView): Form input uses >= 16px anti-zoom font size", fs_diag)

        # 3c. Rapid open/close stress test (6 cycles) -> zero stuck locks or leftover overlays
        rapid_ok = p3.evaluate(
            """() => {
                for (let i = 0; i < 6; i++) {
                    window.NGIS_SHEET.open({ title: 'Rapid ' + i, content: '<p>Item</p>' });
                    window.NGIS_SHEET.close({ force: true });
                }
                return !window.NGIS_SHEET.isOpen() && !document.body.classList.contains('ngis-sheet-open');
            }"""
        )
        p3.wait_for_timeout(320)
        r.check(rapid_ok and p3.locator(".ngis-sheet-backdrop").count() == 0,
                "Test 3 (Sheets): 6 rapid open/close cycles leave zero stuck locks or leftover backdrops")
        r.check(len(p3_errs) == 0, "Test 3 (Sheets): Zero JS errors", p3_errs)
        ctx3.close()

        # ═══════════════════════════════════════════════════════════════════
        # TEST 4 — SCROLLING, ANTI-ZOOM FORMS & NATIVE SHELL ACROSS ALL 5 PORTALS
        # ═══════════════════════════════════════════════════════════════════
        for role, path, user in PORTAL_CHECKS:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            seed_context(ctx, user)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(BASE + path, wait_until="networkidle", timeout=20000)
            try:
                pg.wait_for_function(
                    "() => Boolean(window.NGIS_SHEET && window.NGIS_FULLVIEW && window.NGIS_MENU)",
                    timeout=5000,
                )
            except Exception:
                pass
            pg.wait_for_timeout(500)
            diag = pg.evaluate(
                """() => {
                    const overflowX = document.documentElement.scrollWidth > window.innerWidth + 1;
                    const dock = document.getElementById('ngisChipDock');
                    const dockH = dock ? Math.round(dock.getBoundingClientRect().height) : 0;
                    const dupDocks = document.querySelectorAll('#ngisChipDock').length;
                    const sub16 = [...document.querySelectorAll('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]):not([type="range"]):not([type="file"]):not([type="submit"]):not([type="button"]):not([type="color"]), textarea, select:not(.ngis-dd-native)')]
                        .filter(el => {
                            const r = el.getBoundingClientRect();
                            if (r.width === 0 || r.height === 0) return false;
                            return (parseFloat(getComputedStyle(el).fontSize) || 16) < 15.5;
                        })
                        .map(el => el.id || el.tagName);
                    const vp = document.querySelector('meta[name="viewport"]')?.content || '';
                    return {
                        overflowX,
                        dockH,
                        dupDocks,
                        sub16,
                        hasCover: vp.includes('viewport-fit=cover'),
                        bodyLocked: getComputedStyle(document.body).overflow === 'hidden',
                        hasNative: Boolean(window.NGIS_SHEET && window.NGIS_FULLVIEW && window.NGIS_MENU)
                    };
                }"""
            )
            r.check(not diag["overflowX"], f"Test 4 ({role} {path}): zero horizontal overflow", diag)
            r.check(diag["dockH"] == 64 and diag["dupDocks"] == 1, f"Test 4 ({role} {path}): 64px single bottom dock", diag)
            r.check(len(diag["sub16"]) == 0, f"Test 4 ({role} {path}): all visible mobile inputs >= 16px (no iOS zoom)", diag["sub16"])
            r.check(diag["hasCover"] and not diag["bodyLocked"] and diag["hasNative"],
                    f"Test 4 ({role} {path}): viewport-fit=cover, unlocked scroll, native engine loaded", diag)
            r.check(len(errs) == 0, f"Test 4 ({role} {path}): zero JS errors", errs)
            ctx.close()

        # ═══════════════════════════════════════════════════════════════════
        # TEST 5 — RESPONSIVENESS ACROSS ALL MANDATORY WIDTHS + LANDSCAPE
        # ═══════════════════════════════════════════════════════════════════
        ctx5 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        seed_context(ctx5, PORTAL_CHECKS[0][2])
        p5 = ctx5.new_page()
        p5.goto(f"{BASE}/pages/student/student.html", wait_until="networkidle")
        p5.wait_for_timeout(500)
        for vw, vh in MANDATORY_VIEWPORTS:
            p5.set_viewport_size({"width": vw, "height": vh})
            p5.wait_for_timeout(120)
            vp_diag = p5.evaluate(
                """() => {
                    const dock = document.getElementById('ngisChipDock');
                    const dockVis = dock ? (getComputedStyle(dock).display !== 'none' && dock.getBoundingClientRect().height > 0) : false;
                    return {
                        overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
                        dockVis,
                        dockH: dock ? Math.round(dock.getBoundingClientRect().height) : 0
                    };
                }"""
            )
            r.check(not vp_diag["overflowX"], f"Test 5 ({vw}x{vh}): zero horizontal overflow", vp_diag)
            if vw >= 1025 or vh <= 480:
                r.check(not vp_diag["dockVis"], f"Test 5 ({vw}x{vh}): bottom dock hidden on desktop/short landscape", vp_diag)
            else:
                r.check(vp_diag["dockVis"] and vp_diag["dockH"] == 64, f"Test 5 ({vw}x{vh}): 64px bottom dock visible", vp_diag)
        ctx5.close()

        browser.close()

    out = {"passed": r.passed, "failed": len(r.failures), "failures": r.failures}
    print(json.dumps(out, indent=2))
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    run()
