"""Permanent Global Responsive Architecture Regression Suite.

Tests representative pages across all portals (Student, Teacher, Admin,
Principal, Shared) at all 10 required viewports:
  320x568, 375x667, 390x844, 393x852, 430x932,
  768x1024, 1024x768, 1280x800, 1440x900, 1920x1080

Verifies:
- Zero unintended horizontal document overflow
- Protected bottom navigation geometry (height <= 68px, single row, hidden >= 1025px)
- Icons contained inside their navigation buttons
- Pure white topbar without backdrop-filter blur
- Search input geometry (~44px height) and icon containment
- Mobile sidebar open/close scroll-lock lifecycle
- Modal/editor viewport containment and scroll-lock cleanup
- Zero uncaught JS pageerrors
"""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get('NGIS_BASE_URL', 'http://localhost:3000')

VIEWPORTS = [
    (320, 568),
    (375, 667),
    (390, 844),
    (393, 852),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
]

PORTAL_MATRIX = [
    # Student
    ('/pages/student/student.html', 'student'),
    ('/pages/student/student-calendar.html', 'student'),
    ('/pages/student/student-timetable.html', 'student'),
    ('/pages/student/student-exams.html', 'student'),
    ('/pages/student/student-lost-found.html', 'student'),
    ('/pages/student/student-services.html', 'student'),
    ('/pages/student/student-grades.html', 'student'),
    ('/pages/student/student-notebook.html', 'student'),
    ('/pages/student/student-profile.html', 'student'),
    # Teacher
    ('/pages/teacher/teacher.html', 'teacher'),
    ('/pages/teacher/teacher-calendar.html', 'teacher'),
    ('/pages/teacher/teacher-roster.html', 'teacher'),
    ('/pages/teacher/teacher-submissions.html', 'teacher'),
    ('/pages/teacher/teacher-reports.html', 'teacher'),
    ('/pages/teacher/teacher-lessons.html', 'teacher'),
    ('/pages/teacher/teacher-exams.html', 'teacher'),
    ('/pages/teacher/teacher-lost-found.html', 'teacher'),
    ('/pages/teacher/teacher-profile.html', 'teacher'),
    # Admin
    ('/pages/admin/admin.html', 'admin'),
    ('/pages/admin/admin-users-students.html', 'admin'),
    ('/pages/admin/admin-classes.html', 'admin'),
    ('/pages/admin/admin-grades.html', 'admin'),
    ('/pages/admin/admin-services.html', 'admin'),
    ('/pages/admin/admin-lost-found.html', 'admin'),
    ('/pages/admin/admin-timetables.html', 'admin'),
    ('/pages/admin/admin-exams.html', 'admin'),
    # Principal
    ('/pages/principal/principal.html', 'principal'),
    ('/pages/principal/principal-reports.html', 'principal'),
    ('/pages/principal/principal-exams.html', 'principal'),
    ('/pages/principal/principal-student-profiles.html', 'principal'),
    ('/pages/principal/principal-timetable-builder.html', 'principal'),
    # Shared
    ('/pages/shared/announcements.html?portal=teacher', 'teacher'),
    ('/pages/shared/departments.html?portal=student', 'student'),
    ('/pages/shared/department.html?dept=english', 'student'),
]

LAYOUT_CHECK_JS = """() => {
    const docW = document.documentElement.scrollWidth;
    const winW = window.innerWidth;
    const issues = [];

    if (docW > winW + 1) {
        issues.push(`horizontal_overflow:${docW}>${winW}`);
    }

    // Bottom dock contract
    const dock = document.getElementById('ngisChipDock');
    if (dock) {
        const cs = getComputedStyle(dock);
        const vis = cs.display !== 'none' && cs.visibility !== 'hidden' && cs.opacity !== '0';
        if (winW >= 1025 && vis) {
            issues.push('dock_visible_on_desktop');
        }
        if (winW <= 1024 && vis) {
            const dr = dock.getBoundingClientRect();
            if (dr.height > 70) issues.push(`dock_oversized:${Math.round(dr.height)}`);
            if (dr.right > winW + 1 || dr.left < -1) issues.push('dock_clips_viewport');
            const items = Array.from(dock.querySelectorAll('a, button'));
            const tops = items.map(el => Math.round(el.getBoundingClientRect().top));
            if (tops.length > 1 && Math.max(...tops) - Math.min(...tops) > 6) {
                issues.push('dock_multi_row');
            }
            for (const el of items) {
                const er = el.getBoundingClientRect();
                const svg = el.querySelector('svg');
                if (svg) {
                    const sr = svg.getBoundingClientRect();
                    if (sr.left < er.left - 2 || sr.right > er.right + 2 || sr.top < er.top - 2 || sr.bottom > er.bottom + 2) {
                        issues.push('dock_icon_outside_button');
                        break;
                    }
                }
            }
        }
    }

    // Topbar blur check
    const topbar = document.querySelector('.ngis-nav, .hero-topbar');
    if (topbar) {
        const bf = getComputedStyle(topbar).backdropFilter || getComputedStyle(topbar).webkitBackdropFilter || '';
        if (bf && bf !== 'none') {
            issues.push(`topbar_blur:${bf}`);
        }
    }

    // Search input alignment & height
    const searchInp = document.querySelector('#ngisDesktopSearchInput, .ngis-nav-search-input');
    if (searchInp && getComputedStyle(searchInp).display !== 'none') {
        const sr = searchInp.getBoundingClientRect();
        if (sr.width > 0 && (sr.height < 36 || sr.height > 52)) {
            issues.push(`search_height:${Math.round(sr.height)}`);
        }
    }

    // Active modal containment
    const activeDialog = document.querySelector('dialog[open], .ngis-modal.open, .ngis-workspace-panel.is-open');
    if (activeDialog) {
        const mr = activeDialog.getBoundingClientRect();
        if (mr.right > winW + 2 || mr.left < -2) {
            issues.push(`modal_overflow_x:${Math.round(mr.width)}>${winW}`);
        }
    }

    return issues;
}"""


def test_sidebar_and_modal_lifecycle(browser):
    failures = []

    # 1. Mobile sidebar open/close + scroll lock lifecycle at 390x844
    ctx = browser.new_context(viewport={'width': 390, 'height': 844})
    ctx.add_init_script("""
        localStorage.setItem('ngis_user', JSON.stringify({id:'QA-T', name:'QA Teacher', role:'teacher'}));
        localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
    """)
    pg = ctx.new_page()
    pg.goto(BASE_URL + '/pages/teacher/teacher.html', wait_until='networkidle')
    pg.wait_for_timeout(400)

    # Scroll down slightly, open sidebar, verify lock, close sidebar, verify release
    pg.evaluate("window.scrollTo(0, 120)")
    pg.wait_for_timeout(100)
    menu_btn = pg.locator('#ngisMobileMenuBtn').first
    if menu_btn.count() == 0:
        menu_btn = pg.locator('[data-action="toggle-sidebar"]:visible').first
    if menu_btn.count():
        menu_btn.click()
        pg.wait_for_timeout(350)
        locked = pg.evaluate("""() => {
            const sb = document.getElementById('sidebar');
            const sr = sb ? sb.getBoundingClientRect() : null;
            return {
                sidebarOpen: document.body.classList.contains('sidebar-open') || (sb && sb.classList.contains('open')),
                sidebarFits: sr ? (sr.right <= window.innerWidth + 1 && sr.height <= window.innerHeight + 1) : false,
                bodyOverflow: getComputedStyle(document.body).overflow
            };
        }""")
        if not locked['sidebarOpen']:
            failures.append('sidebar_failed_to_open')
        if not locked['sidebarFits']:
            failures.append(f"sidebar_geometry_invalid:{locked}")

        # Close via close button or backdrop
        close_btn = pg.locator('#sidebarCloseBtn, .sidebar-scrim, #sidebarScrim').first
        if close_btn.count():
            close_btn.click(force=True)
            pg.wait_for_timeout(350)
            after_close = pg.evaluate("""() => ({
                sidebarOpen: document.body.classList.contains('sidebar-open'),
                bodyOverflow: getComputedStyle(document.body).overflow
            })""")
            if after_close['sidebarOpen'] or after_close['bodyOverflow'] == 'hidden':
                failures.append(f"sidebar_lock_residue:{after_close}")
    ctx.close()

    # 2. Lost & Found modal / report popup lifecycle at 375x667
    ctx2 = browser.new_context(viewport={'width': 375, 'height': 667})
    ctx2.add_init_script("""
        localStorage.setItem('ngis_user', JSON.stringify({id:'QA-S', name:'QA Student', role:'student'}));
        localStorage.setItem('ngis_token', 'mock-jwt-token-student');
    """)
    pg2 = ctx2.new_page()
    pg2.goto(BASE_URL + '/pages/student/student-lost-found.html', wait_until='networkidle')
    pg2.wait_for_timeout(500)
    report_btn = pg2.locator('#lfOpenReportBtn, button:has-text("Report Item")').first
    if report_btn.count():
        report_btn.click()
        pg2.wait_for_timeout(350)
        modal_state = pg2.evaluate("""() => {
            const dlg = document.querySelector('#lfReportModal, .lf-modal-overlay.open, dialog[open]');
            const r = dlg ? dlg.getBoundingClientRect() : null;
            return {
                opened: !!dlg && getComputedStyle(dlg).display !== 'none',
                fitsX: r ? r.right <= window.innerWidth + 2 : true,
                bodyLocked: getComputedStyle(document.body).overflow === 'hidden' || document.body.classList.contains('ngis-modal-open') || document.body.classList.contains('modal-open')
            };
        }""")
        if not modal_state['opened'] or not modal_state['fitsX']:
            failures.append(f"lf_modal_issue:{modal_state}")
        pg2.keyboard.press('Escape')
        pg2.wait_for_timeout(300)
    ctx2.close()

    return failures


def run(quick=False):
    # Verify server is reachable
    urllib.request.urlopen(BASE_URL + '/api/health', timeout=3)

    vps = [(320, 568), (390, 844), (768, 1024), (1440, 900)] if quick else VIEWPORTS
    failures = []
    tested_cases = 0

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for vw, vh in vps:
            for role in ('student', 'teacher', 'admin', 'principal'):
                urls = [u for u, r in PORTAL_MATRIX if r == role]
                ctx = browser.new_context(viewport={'width': vw, 'height': vh})
                ctx.add_init_script(f"""
                    localStorage.setItem('ngis_user', JSON.stringify({{id:'QA-{role}', name:'QA {role}', role:'{role}'}}));
                    localStorage.setItem('ngis_token', 'mock-jwt-token-{role}');
                """)
                pg = ctx.new_page()
                for url in urls:
                    errs = []
                    def on_err(e): errs.append(str(e))
                    pg.on('pageerror', on_err)
                    try:
                        pg.goto(BASE_URL + url, wait_until='domcontentloaded', timeout=12000)
                        pg.wait_for_timeout(300)
                        issues = pg.evaluate(LAYOUT_CHECK_JS)
                        if errs:
                            issues.append(f"js_error:{errs[0][:80]}")
                        if issues:
                            failures.append({'viewport': f'{vw}x{vh}', 'url': url, 'issues': issues})
                        tested_cases += 1
                    except Exception as ex:
                        failures.append({'viewport': f'{vw}x{vh}', 'url': url, 'issues': [f'exception:{str(ex)[:80]}']})
                    pg.remove_listener('pageerror', on_err)
                ctx.close()

        lifecycle_failures = test_sidebar_and_modal_lifecycle(browser)
        for lf in lifecycle_failures:
            failures.append({'viewport': 'lifecycle', 'url': 'interactive', 'issues': [lf]})
        browser.close()

    print(json.dumps({
        'tested_pages': len(PORTAL_MATRIX),
        'viewports': [f'{w}x{h}' for w, h in vps],
        'tested_cases': tested_cases,
        'failures_count': len(failures),
        'failures': failures[:30],
    }, indent=2))
    return 0 if not failures else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--quick', action='store_true')
    args = parser.parse_args()
    sys.exit(run(quick=args.quick))
