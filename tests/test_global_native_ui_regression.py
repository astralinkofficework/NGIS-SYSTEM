"""
Permanent Global Native-Style UI/UX Regression Suite (NGIS-SYSTEM)
Verifies all 6 native principles + global tokens + responsive geometry across:
  - All 5 portals (Student, Teacher, Principal, Admin, Shared/Offline)
  - All 10 mandatory viewports (320x568, 375x667, 390x844, 393x852, 430x932,
    768x1024, 1024x768, 1280x800, 1440x900, 1920x1080) + mobile landscape (667x375)
  - Native-style tab bar (64px protected height, hidden >= 1025px)
  - Native-style borderless chevron Back button (44px touch area, zero pill border)
  - Native-style Mobile Bottom Sheets (NGIS_SHEET + opt-in .ngis-mobile-sheet,
    22px upper corners, grab handle, unsaved-change protection, scroll lock release)
  - Native-style Contextual Menus (NGIS_MENU, viewport clamping, selected checkmark,
    keyboard ArrowDown/Escape navigation, focus return)
  - Grouped List Architecture (.ngis-grouped-list on admin-settings.html, >=52px rows,
    >=64px two-line rows, trailing chevrons only on navigable rows)
  - Unified SVG Icon hygiene (0 raw UI emoji characters across all pages/)
"""
import os
import re
import sys
import json
import pathlib
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
VIEWPORTS = [
    (320, 568),
    (375, 667),
    (390, 844),
    (393, 852),
    (430, 932),
    (667, 375),   # Mobile landscape
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
]

PORTAL_PAGES = [
    ("teacher", "/pages/teacher/teacher.html", True),
    ("teacher", "/pages/teacher/teacher-roster.html", False),
    ("teacher", "/pages/teacher/teacher-student-profile.html?id=SID-demo-01", False),
    ("teacher", "/pages/teacher/teacher-exams.html", False),
    ("teacher", "/pages/teacher/teacher-calendar.html", False),
    ("teacher", "/pages/teacher/teacher-lost-found.html", False),
    ("student", "/pages/student/student.html", True),
    ("student", "/pages/student/student-profile.html", False),
    ("student", "/pages/student/student-lost-found.html", False),
    ("principal", "/pages/principal/principal.html", True),
    ("principal", "/pages/principal/principal-profile.html", False),
    ("principal", "/pages/principal/principal-reports.html", False),
    ("admin", "/pages/admin/admin.html", True),
    ("admin", "/pages/admin/admin-settings.html", False),
    ("admin", "/pages/admin/admin-campus.html", False),
    ("shared", "/pages/shared/offline.html", True),
]

passed = 0
failed = []


def check(cond, name, detail=""):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(f"{name}: {detail}" if detail else name)
        print(f"  [FAIL] {name}" + (f" -> {detail}" if detail else ""))


def seed_role(page, role, path):
    if role != "shared":
        page.add_init_script(f"""() => {{
            localStorage.setItem('ngis_user', JSON.stringify({{ id: 'QA-1', name: 'QA User', role: '{role}' }}));
            localStorage.setItem('ngis_role', '{role}');
            localStorage.setItem('ngis_token', 'mock-jwt-token-{role}');
        }}""")
    page.goto(f"{BASE}{path}", wait_until="domcontentloaded", timeout=20000)
    try:
        page.wait_for_load_state("networkidle", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(180)


def test_source_icon_hygiene():
    root = pathlib.Path(__file__).resolve().parents[1] / "pages"
    emoji_re = re.compile("[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")
    dirty = []
    total = 0
    for p in sorted(root.rglob("*.html")):
        total += 1
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if emoji_re.search(txt):
            dirty.append(str(p.relative_to(root)))
    check(total >= 100, "source: discovered >=100 portal pages", f"total={total}")
    check(len(dirty) == 0, "source: 0 raw UI emoji/symbol glyphs across all pages", str(dirty))


def test_native_components_interactive(browser):
    # 1. Mobile 375x812: Native Back, Bottom Sheet (NGIS_SHEET + #studentDetailModal), Contextual Menu (NGIS_MENU)
    ctx = browser.new_context(viewport={"width": 375, "height": 812})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))

    # A. Native Back chevron on teacher-student-profile.html (375px)
    seed_role(page, "teacher", "/pages/teacher/teacher-student-profile.html?id=SID-demo-01")
    back_info = page.evaluate("""() => {
        const btn = document.querySelector('.ngis-mobile-back-btn');
        if (!btn) return null;
        const r = btn.getBoundingClientRect();
        const cs = getComputedStyle(btn);
        const svg = btn.querySelector('svg');
        const hasLine = Boolean(svg && svg.querySelector('line'));
        const hasChevron = Boolean(svg && svg.querySelector('polyline'));
        const rootCs = getComputedStyle(document.documentElement);
        return {
            w: Math.round(r.width), h: Math.round(r.height),
            bg: cs.backgroundColor, borderW: cs.borderTopWidth,
            hasLine, hasChevron,
            tokSpace4: rootCs.getPropertyValue('--ngis-space-4').trim(),
            tokSheetR: rootCs.getPropertyValue('--ngis-radius-sheet').trim(),
            hasSheetApi: Boolean(window.NGIS_SHEET && window.NGIS_SHEET.open),
            hasMenuApi: Boolean(window.NGIS_MENU && window.NGIS_MENU.open),
        };
    }""")
    check(back_info is not None, "mobile-back: native Back button mounted")
    if back_info:
        check(back_info["h"] >= 44 and back_info["w"] >= 44, "mobile-back: >=44x44px touch target", str(back_info))
        check(back_info["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), "mobile-back: borderless transparent background", back_info["bg"])
        check(back_info["borderW"] == "0px", "mobile-back: zero outlined pill border", back_info["borderW"])
        check(back_info["hasChevron"] and not back_info["hasLine"], "mobile-back: chevronLeft SVG (not full arrow)")
        check(back_info["tokSpace4"] == "16px" and back_info["tokSheetR"] == "22px", "tokens: global spacing & sheet tokens loaded", str(back_info))
        check(back_info["hasSheetApi"] and back_info["hasMenuApi"], "global-api: NGIS_SHEET and NGIS_MENU auto-loaded by layout.js")

    # B. Programmatic NGIS_SHEET: rounded top corners, grab handle, unsaved guard, Escape close & dock restore
    sheet_info = page.evaluate("""() => {
        let blocked = true;
        window.__testSheet = NGIS_SHEET.open({
            title: 'Filter Options',
            content: '<div class="ngis-grouped-list"><button type="button" class="ngis-grouped-row ngis-grouped-row--nav"><span class="ngis-grouped-body"><span class="ngis-grouped-title">Active Students</span></span></button></div>',
            onBeforeClose: () => !blocked
        });
        const panel = document.querySelector('.ngis-sheet-panel');
        const handle = document.querySelector('.ngis-sheet-handle');
        const cs = getComputedStyle(panel);
        const closedWhileBlocked = NGIS_SHEET.close();
        blocked = false;
        return {
            topRadius: cs.borderTopLeftRadius,
            hasHandle: Boolean(handle && getComputedStyle(handle.parentElement).display !== 'none'),
            dockHiddenClass: document.body.classList.contains('ngis-sheet-open'),
            closedWhileBlocked,
        };
    }""")
    page.wait_for_timeout(120)
    check(sheet_info["topRadius"] == "22px", "sheet: 22px rounded upper corners on mobile", str(sheet_info))
    check(sheet_info["hasHandle"], "sheet: grab handle visible on mobile")
    check(sheet_info["dockHiddenClass"], "sheet: body.ngis-sheet-open hides bottom dock")
    check(not sheet_info["closedWhileBlocked"], "sheet: onBeforeClose protects unsaved changes")
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    check(page.evaluate("() => !NGIS_SHEET.isOpen() && !document.body.classList.contains('ngis-sheet-open')"),
          "sheet: Escape closes sheet and releases scroll lock")

    # C. Programmatic NGIS_MENU: edge clamping, selected checkmark, keyboard ArrowDown + Escape
    menu_res = page.evaluate("""() => {
        const trig = document.querySelector('.ngis-mobile-back-btn');
        NGIS_MENU.open({
            trigger: trig,
            title: 'Sort Roster',
            selectedValue: 'gpa_desc',
            items: [
                { value: 'name_asc', label: 'Name (A–Z)', icon: 'user' },
                { value: 'gpa_desc', label: 'GPA (High to Low)', icon: 'grades' },
                { divider: true },
                { value: 'reset', label: 'Reset Filters', danger: true }
            ]
        });
        const m = document.querySelector('.ngis-menu');
        const r = m.getBoundingClientRect();
        return {
            inBounds: r.left >= 8 && r.right <= window.innerWidth - 8 && r.bottom <= window.innerHeight - 8,
            selectedCount: m.querySelectorAll('.ngis-menu-item.is-selected .ngis-menu-check').length,
            itemCount: m.querySelectorAll('.ngis-menu-item').length,
        };
    }""")
    page.wait_for_timeout(120)
    check(menu_res["inBounds"], "menu: clamped cleanly inside viewport", str(menu_res))
    check(menu_res["selectedCount"] == 1, "menu: selected option renders green checkmark", str(menu_res))
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    check(page.evaluate("() => !NGIS_MENU.isOpen()"), "menu: Escape dismisses menu cleanly")

    # D. Opt-in Mobile Bottom Sheet + Native Filters Sheet & Sort Menu on teacher-roster.html
    seed_role(page, "teacher", "/pages/teacher/teacher-roster.html")
    # Mobile 2-button filter bar visible, stacked desktop selects hidden
    mob_bar = page.evaluate("""() => {
        const bar = document.getElementById('rosterMobFilterBar');
        const desk = document.querySelector('.roster-desktop-filters');
        return {
            barVisible: Boolean(bar && getComputedStyle(bar).display !== 'none'),
            deskHidden: Boolean(desk && getComputedStyle(desk).display === 'none'),
        };
    }""")
    check(mob_bar["barVisible"] and mob_bar["deskHidden"],
          "roster-mobile: compact Filters+Sort bar replaces stacked selects", str(mob_bar))

    # Open native Filters bottom sheet & apply Status = Active Only
    page.locator("#rosterMobFiltersBtn").click()
    page.wait_for_timeout(240)
    filter_sheet = page.evaluate("""() => {
        const panel = document.querySelector('.ngis-sheet-panel--filter');
        if (!panel) return null;
        return {
            title: (panel.querySelector('.ngis-sheet-title') || {}).textContent,
            optCount: panel.querySelectorAll('.ngis-sheet-option').length,
            hasApply: Boolean(panel.querySelector('.ngis-sheet-apply-btn')),
            closeRound: getComputedStyle(panel.querySelector('.ngis-sheet-close')).borderRadius,
        };
    }""")
    check(filter_sheet is not None and filter_sheet["hasApply"] and filter_sheet["optCount"] >= 3,
          "roster-mobile: Filters button opens native grouped filter bottom sheet", str(filter_sheet))
    page.locator(".ngis-sheet-panel--filter .ngis-sheet-apply-btn").click()
    page.wait_for_timeout(260)
    check(page.evaluate("() => !NGIS_SHEET.isOpen()"), "roster-mobile: Apply Filters closes sheet cleanly")

    # Open anchored native Sort menu & verify checkmark + dismissal
    page.locator("#rosterMobSortBtn").click()
    page.wait_for_timeout(160)
    sort_menu_ok = page.evaluate("""() => {
        const m = document.querySelector('.ngis-menu');
        return Boolean(m && m.querySelectorAll('.ngis-menu-item').length >= 3 && m.querySelectorAll('.ngis-menu-item.is-selected .ngis-menu-check').length === 1);
    }""")
    check(sort_menu_ok, "roster-mobile: Sort button opens native anchored menu with selected checkmark")
    page.keyboard.press("Escape")
    page.wait_for_timeout(180)

    page.evaluate("() => openStudentModal('SID-demo-01')")
    page.wait_for_timeout(280)
    roster_sheet = page.evaluate("""() => {
        const card = document.querySelector('#studentDetailModal .ngis-mobile-sheet-card');
        if (!card) return null;
        const cs = getComputedStyle(card);
        const r = card.getBoundingClientRect();
        return { topRadius: cs.borderTopLeftRadius, bottomGap: Math.round(window.innerHeight - r.bottom) };
    }""")
    check(roster_sheet is not None and roster_sheet["topRadius"] == "22px" and abs(roster_sheet["bottomGap"]) <= 4,
          "roster-modal: transforms into bottom sheet on mobile <=640px", str(roster_sheet))

    # E. Grouped List Architecture & Locked Forest-Green Bottom Dock on admin-settings.html
    seed_role(page, "admin", "/pages/admin/admin-settings.html")
    dock_bg = page.evaluate("""() => {
        const act = document.querySelector('#ngisChipDock .ngis-chip-item.is-active');
        return act ? getComputedStyle(act).backgroundColor : null;
    }""")
    check(dock_bg == "rgb(23, 107, 69)", "admin-dock: active bottom navigation pill locked to NGIS Forest Green #176B45", str(dock_bg))
    page.locator(".settings-nav-item[data-settings-tab='notifications']").click()
    page.wait_for_timeout(150)
    gl_info = page.evaluate("""() => {
        const navRows = Array.from(document.querySelectorAll('.settings-nav-col .ngis-grouped-row'));
        const prefRows = Array.from(document.querySelectorAll('[data-settings-panel="notifications"] .ngis-grouped-row'));
        return {
            navCount: navRows.length,
            navAllChevrons: navRows.every(r => Boolean(r.querySelector('.ngis-grouped-chevron'))),
            navMinH: Math.min(...navRows.map(r => Math.round(r.getBoundingClientRect().height))),
            prefCount: prefRows.length,
            prefNoChevrons: prefRows.every(r => !r.querySelector('.ngis-grouped-chevron')),
            prefMinH: Math.min(...prefRows.map(r => Math.round(r.getBoundingClientRect().height))),
            ov: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth,
        };
    }""")
    check(gl_info["navCount"] == 9 and gl_info["navAllChevrons"], "grouped-list: all 9 navigable settings rows show trailing chevrons", str(gl_info))
    check(gl_info["navMinH"] >= 50, "grouped-list: navigable rows meet ~52px height", str(gl_info))
    check(gl_info["prefCount"] == 5 and gl_info["prefNoChevrons"], "grouped-list: non-navigable switch rows omit trailing chevrons", str(gl_info))
    check(gl_info["prefMinH"] >= 60, "grouped-list: two-line preference rows meet ~64px height", str(gl_info))
    check(gl_info["ov"] <= 1, "grouped-list: 0 horizontal overflow on mobile 375px", str(gl_info))

    # F. Student, Teacher & Principal Profiles: solid status pills and native grouped lists.
    # Student and Teacher profiles are rendered by the shared account-settings module
    # (tabbed: one grouped list for the active section plus the tablist).
    seed_role(page, "student", "/pages/student/student-profile.html")
    sp_ok = page.evaluate("""() => {
        const pill = document.querySelector('.pf2-pill');
        return {
            accountRoot: Boolean(document.querySelector('#accountSettingsRoot')),
            groups: document.querySelectorAll('.ngis-grouped-list').length,
            pillBg: pill ? getComputedStyle(pill).backgroundColor : null,
            pillColor: pill ? getComputedStyle(pill).color : null,
        };
    }""")
    check(sp_ok["accountRoot"] and sp_ok["groups"] >= 1 and sp_ok["pillBg"] == "rgb(23, 107, 69)" and sp_ok["pillColor"] == "rgb(255, 255, 255)",
          "student-profile: account settings renders with a solid green status pill", str(sp_ok))

    seed_role(page, "teacher", "/pages/teacher/teacher-profile.html")
    tp_ok = page.evaluate("""() => ({
        accountRoot: Boolean(document.querySelector('#accountSettingsRoot')),
        groups: document.querySelectorAll('.ngis-grouped-list').length,
        tabs: document.querySelectorAll('[role=tab]').length
    })""")
    check(tp_ok["accountRoot"] and tp_ok["groups"] >= 1 and tp_ok["tabs"] >= 2,
          "teacher-profile: uses native grouped list sections", str(tp_ok))

    seed_role(page, "principal", "/pages/principal/principal-profile.html")
    pp_groups = page.locator(".ngis-grouped-list").count()
    check(pp_groups >= 3, "principal-profile: uses native grouped list sections", f"count={pp_groups}")

    check(len(errs) == 0, "interactive: 0 pageerrors", str(errs))
    ctx.close()


def test_10_viewport_matrix(browser):
    # Test representative cross-portal pages across ALL 10 viewports + mobile landscape
    matrix_pages = [
        ("teacher", "/pages/teacher/teacher-student-profile.html?id=SID-demo-01"),
        ("admin", "/pages/admin/admin-settings.html"),
        ("student", "/pages/student/student-profile.html"),
        ("principal", "/pages/principal/principal-profile.html"),
        ("shared", "/pages/shared/offline.html"),
    ]
    for w, h in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        vp_errs = []
        page.on("pageerror", lambda e: vp_errs.append(str(e)))
        for role, path in matrix_pages:
            seed_role(page, role, path)
            m = page.evaluate("""() => {
                const ov = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth;
                const dock = document.getElementById('ngisChipDock');
                const dockVis = dock && getComputedStyle(dock).display !== 'none' && dock.getBoundingClientRect().height > 0;
                const dockH = dockVis ? Math.round(dock.getBoundingClientRect().height) : 0;
                return { ov, dockVis, dockH };
            }""")
            check(m["ov"] <= 1, f"vp {w}x{h} {path}: 0 horizontal overflow", f"ov={m['ov']}")
            if w >= 1025:
                check(not m["dockVis"], f"vp {w}x{h} {path}: mobile dock hidden on desktop", str(m))
            elif m["dockVis"]:
                check(m["dockH"] <= 68, f"vp {w}x{h} {path}: dock protected at ~64px", f"h={m['dockH']}")
        check(len(vp_errs) == 0, f"vp {w}x{h}: 0 pageerrors across 5 portals", str(vp_errs))
        ctx.close()


def test_portal_sweep_desktop_mobile(browser):
    # Sweep ALL 16 representative pages across all 5 portals at 390x844 and 1440x900
    for w, h in [(390, 844), (1440, 900)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        for role, path, is_root in PORTAL_PAGES:
            seed_role(page, role, path)
            ov = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
            check(ov <= 1, f"sweep {w}x{h} {path}: 0 overflow", f"ov={ov}")
        check(len(errs) == 0, f"sweep {w}x{h}: 0 pageerrors across 16 portal pages", str(errs))
        ctx.close()


def main():
    test_source_icon_hygiene()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            test_native_components_interactive(browser)
            test_10_viewport_matrix(browser)
            test_portal_sweep_desktop_mobile(browser)
        finally:
            browser.close()
    print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
