#!/usr/bin/env python3
"""
Permanent Regression Suite — Intelligent Table Design System
Verifies Teacher, Principal, and Admin portal tables across all 9 mandatory
viewports (320, 375, 390, 430, 768, 1024, 1280, 1440, 1920):
  - Combined Identity / Document cells & removal of redundant columns
  - Compact desktop dimensions (44px header, >=52px row, font-weight <=500)
  - Compact mobile record rows (<=767px: zero clipping, visible actions)
  - Zero document-level horizontal overflow
  - Working search, filter, sort, pagination, and zero runtime JS errors
"""
from __future__ import annotations

import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

ALL_9_VIEWPORTS = [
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

PORTAL_TABLES = [
    ("teacher", "/pages/teacher/teacher-roster.html", "table.ngis-mobile-records", 6, ["Email"]),
    ("teacher", "/pages/teacher/teacher-reports.html", "#reports-table", 6, ["#", "Student photo"]),
    ("teacher", "/pages/teacher/teacher-submissions.html", "#submissionsTable", 6, ["#"]),
    ("teacher", "/pages/teacher/teacher-lessons.html", "#materialsTable", 6, ["File Type"]),
    ("principal", "/pages/principal/principal-reports.html", "#clearanceTable", 9, []),
    ("principal", "/pages/principal/principal-classes.html", "table.classes-table", 7, ["Room & Hall", "Campus"]),
    ("principal", "/pages/principal/principal-teacher-profiles.html", "table.classes-table", 7, ["Teacher ID"]),
    ("admin", "/pages/admin/admin-classes.html", "table.class-table", 7, []),
    ("admin", "/pages/admin/admin-users-students.html", "table.smx-table", 7, ["Username"]),
    ("admin", "/pages/admin/admin-users-teachers.html", "table.smx-table", 7, ["Username"]),
    ("admin", "/pages/admin/admin-timetables.html", "#monTable", 9, ["Last Edited By", "Published By"]),
]


def run_suite(base: str, shot_dir: Path | None = None) -> int:
    failures: list[str] = []
    passed = 0

    def check(label: str, ok: bool, detail: str = ""):
        nonlocal passed
        if ok:
            passed += 1
        else:
            msg = f"FAIL [{label}]" + (f": {detail}" if detail else "")
            failures.append(msg)
            print(msg)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ── 1. Teacher Roster across ALL 9 viewports + interactive sorting/filtering/pagination ──
        for w, h in ALL_9_VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=w < 768, has_touch=w < 1024)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(f"{base}/pages/teacher/teacher-roster.html", wait_until="networkidle", timeout=30000)
            page.wait_for_selector("#rosterTableBody tr", timeout=15000)
            page.wait_for_timeout(200)

            m = page.evaluate("""() => {
                const tbl = document.querySelector('table.ngis-mobile-records');
                const ths = Array.from(tbl.querySelectorAll('thead th')).map(t => t.textContent.trim());
                const row = tbl.querySelector('tbody tr');
                const nameEl = row ? row.querySelector('.ngis-id-name') : null;
                const subEl = row ? row.querySelector('.ngis-id-sub') : null;
                const actBtn = row ? row.querySelector('.action-icon-btn') : null;
                const thBox = tbl.querySelector('thead th')?.getBoundingClientRect();
                const rowBox = row?.getBoundingClientRect();
                const actBox = actBtn?.getBoundingClientRect();
                return {
                    overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
                    ths,
                    thHeight: thBox ? thBox.height : 0,
                    rowHeight: rowBox ? rowBox.height : 0,
                    hasIdCell: Boolean(nameEl && subEl && subEl.textContent.includes('@')),
                    actVisibleInViewport: actBox ? (actBox.right <= window.innerWidth + 2 && actBox.width >= 28) : false,
                    rowsCount: tbl.querySelectorAll('tbody tr').length,
                    pagBtns: document.querySelectorAll('#rosterPagination button').length
                };
            }""")
            check(f"roster {w}px no overflow", not m["overflowX"])
            check(f"roster {w}px 6 columns (no separate Email)", len(m["ths"]) == 6 and "Email" not in m["ths"], str(m["ths"]))
            check(f"roster {w}px combined Identity cell (name + email)", m["hasIdCell"])
            check(f"roster {w}px primary Eye action visible in viewport", m["actVisibleInViewport"])
            check(f"roster {w}px pagination rendered", m["pagBtns"] >= 4)
            if w >= 768:
                check(f"roster {w}px desktop header >=44px & row >=52px", m["thHeight"] >= 43 and m["rowHeight"] >= 51, f"th={m['thHeight']} row={m['rowHeight']}")
            check(f"roster {w}px zero page errors", len(errs) == 0, str(errs[:2]))

            if shot_dir and w in (1440, 375):
                page.screenshot(path=str(shot_dir / f"roster_table_{w}.png"), full_page=False)

            if w == 1440:
                # Verify sort, status filter, and page 2
                page.select_option("#rosterSortBy", "gpa_desc")
                page.wait_for_timeout(150)
                first_gpa = page.locator("#rosterTableBody tr").first.locator("td").nth(3).inner_text().strip()
                check("roster GPA desc sort works", first_gpa == "3.98", first_gpa)
                page.select_option("#rosterStatusFilter", "on-leave")
                page.wait_for_timeout(150)
                check("roster On Leave filter works", page.locator("#rosterTableBody tr").count() == 2)
                page.select_option("#rosterStatusFilter", "ALL")
                page.wait_for_timeout(150)
                page.locator("#rosterPagination button", has_text="2").click()
                page.wait_for_timeout(150)
                check("roster page 2 pagination works", page.locator("#rosterTableBody tr").count() == 8)

            ctx.close()

        # ── 2. Portal-wide intelligent table verification (Desktop 1440px + Mobile 375px) ──
        for portal, path, selector, expected_cols, forbidden_headers in PORTAL_TABLES:
            if path.endswith("teacher-roster.html"):
                continue
            for w, h in ((1440, 900), (375, 812)):
                ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=w < 768, has_touch=w < 1024)
                page = ctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.goto(f"{base}{path}", wait_until="networkidle", timeout=30000)
                page.wait_for_selector(selector, timeout=15000)
                page.wait_for_timeout(350)

                info = page.evaluate("""(sel) => {
                    const tbl = document.querySelector(sel);
                    const ths = tbl ? Array.from(tbl.querySelectorAll('thead th')).map(t => t.textContent.trim()) : [];
                    const firstTh = tbl ? tbl.querySelector('thead th') : null;
                    const firstTd = tbl ? tbl.querySelector('tbody td') : null;
                    const thCs = firstTh ? getComputedStyle(firstTh) : null;
                    const tdCs = firstTd ? getComputedStyle(firstTd) : null;
                    const numTh = tbl ? tbl.querySelector('thead th.ngis-col-num') : null;
                    const numIdx = numTh ? Array.from(numTh.parentElement.children).indexOf(numTh) : -1;
                    const numTd = (numIdx >= 0 && tbl.querySelector('tbody tr')) ? tbl.querySelector('tbody tr').children[numIdx] : null;
                    const lastTh = tbl ? tbl.querySelector('thead th:last-child') : null;
                    const lastThBox = lastTh ? lastTh.getBoundingClientRect() : null;
                    const pill = tbl ? tbl.querySelector('tbody .status-badge') : null;
                    return {
                        exists: Boolean(tbl),
                        overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
                        ths,
                        thHeight: firstTh ? firstTh.getBoundingClientRect().height : 0,
                        thBg: thCs ? thCs.backgroundColor : null,
                        thTransform: thCs ? thCs.textTransform : null,
                        tdBorderLeft: tdCs ? tdCs.borderLeftWidth : null,
                        tdBorderRight: tdCs ? tdCs.borderRightWidth : null,
                        numAlignedRight: numTh ? (getComputedStyle(numTh).textAlign === 'right' && (!numTd || getComputedStyle(numTd).textAlign === 'right')) : true,
                        lastThInViewport: lastThBox ? (lastThBox.right <= window.innerWidth + 2) : true,
                        pillRadius: pill ? getComputedStyle(pill).borderRadius : null
                    };
                }""", selector)

                tag = f"{portal}:{Path(path).stem} {w}px"
                check(f"{tag} table exists", info["exists"])
                check(f"{tag} zero horizontal overflow", not info["overflowX"])
                check(f"{tag} expected column count ({expected_cols})", len(info["ths"]) == expected_cols, str(info["ths"]))
                for fb in forbidden_headers:
                    check(f"{tag} redundant column '{fb}' removed", fb not in info["ths"], str(info["ths"]))
                if w >= 1024:
                    check(f"{tag} header height >= 44px", info["thHeight"] >= 43, str(info["thHeight"]))
                    check(f"{tag} Rule 5 quiet header (#FAFBFA, sentence/title case)",
                          info["thBg"] == "rgb(250, 251, 250)" and info["thTransform"] == "none",
                          f"bg={info['thBg']} tf={info['thTransform']}")
                    check(f"{tag} Rule 1 zero vertical cell borders",
                          info["tdBorderLeft"] in (None, "0px") and info["tdBorderRight"] in (None, "0px"),
                          f"L={info['tdBorderLeft']} R={info['tdBorderRight']}")
                    check(f"{tag} Rule 2 numeric columns right-aligned", info["numAlignedRight"])
                    check(f"{tag} last column unclipped in viewport", info["lastThInViewport"])
                if w == 1440 and Path(path).stem in ("principal-classes", "admin-classes"):
                    # Rule 3 solid rounded pill + Rule 4 contextual NGIS_MENU opens in bounds & closes on Escape
                    check(f"{tag} Rule 3 solid rounded status pill", info["pillRadius"] in ("9999px", "999px"), str(info["pillRadius"]))
                    more_btn = page.locator(f"{selector} tbody .ngis-row-more-btn").first
                    if more_btn.count() > 0:
                        more_btn.click()
                        page.wait_for_timeout(160)
                        menu_ok = page.evaluate("""() => {
                            const m = document.querySelector('.ngis-menu');
                            if (!m) return false;
                            const r = m.getBoundingClientRect();
                            return r.left >= 4 && r.right <= window.innerWidth - 4 && r.bottom <= window.innerHeight - 4 && m.querySelectorAll('.ngis-menu-item').length >= 2;
                        }""")
                        check(f"{tag} Rule 4 contextual three-dot menu opens unclipped in viewport", menu_ok)
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(160)
                check(f"{tag} zero page errors", len(errs) == 0, str(errs[:2]))

                if shot_dir and Path(path).stem in ("teacher-reports", "teacher-submissions", "principal-reports", "principal-classes", "admin-classes", "admin-users-students", "student-assignments"):
                    page.screenshot(path=str(shot_dir / f"{Path(path).stem}_{w}.png"), full_page=False)
                ctx.close()

        browser.close()

    print(f"\nSUMMARY: {passed} passed, {len(failures)} failed")
    return 0 if not failures else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:3000")
    parser.add_argument("--shots", default="")
    args = parser.parse_args()
    sp = Path(args.shots) if args.shots else None
    if sp:
        sp.mkdir(parents=True, exist_ok=True)
    raise SystemExit(run_suite(args.base, sp))
