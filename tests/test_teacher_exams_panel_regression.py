#!/usr/bin/env python3
"""
Permanent Regression Test Suite — Examination & Quiz Calendar Panel Architecture
Verifies /pages/teacher/teacher-exams.html across all 9 mandatory viewports
(320, 375, 390, 430, 768, 1024, 1280, 1440, 1920) plus related exam pages.

Protects against:
  - Missing CSS / flex-direction row collapse of #examEditorPanel
  - Published read-only exams showing disabled form inputs or duplicated "View Only" buttons
  - Duplicate "All fields are required unless marked optional." notes
  - Overlapping status badges or overlapping Assigned Classes checkboxes
  - Duplicate Back + Close buttons on mobile
  - Horizontal overflow or crushed calendar width on split/drawer/mobile viewports
  - Stuck scroll locks, backdrops, or bottom navigation visibility on mobile
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

VIEWPORTS = [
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


def rect_overlaps(a, b, tol=1.5):
    return not (
        a["right"] <= b["left"] + tol
        or b["right"] <= a["left"] + tol
        or a["bottom"] <= b["top"] + tol
        or b["bottom"] <= a["top"] + tol
    )


def run_suite(base: str, shot_dir: Path | None = None) -> int:
    failures: list[str] = []
    passed = 0

    def check(label: str, cond: bool, detail: str = ""):
        nonlocal passed
        if cond:
            passed += 1
        else:
            msg = f"FAIL [{label}]" + (f": {detail}" if detail else "")
            failures.append(msg)
            print(msg)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ── 1. Multi-viewport layout & panel architecture checks ──
        for w, h in VIEWPORTS:
            is_mob = w < 1024
            ctx = browser.new_context(
                viewport={"width": w, "height": h},
                is_mobile=w < 768,
                has_touch=w < 1024,
            )
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            # The dev server applies auth_ip_limit (30 /api/auth/* requests per
            # minute per IP). Nine fresh contexts plus other suites in the same
            # minute can legitimately produce HTTP 429 console noise that is not
            # an application error. Same convention as probe_reports_workspace /
            # test_student_classes_component: ignore only that infrastructure noise.
            page.on("console", lambda m: errs.append(m.text)
                    if m.type == "error" and "429" not in m.text and "favicon" not in m.text.lower() else None)
            page.add_init_script("""() => {
                localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
                localStorage.setItem('ngis_demo_mode', '0');
                localStorage.setItem('ngis_user', JSON.stringify({id: 'TCH-2024-042', name: 'Dr. Sarah Jenkins', role: 'teacher'}));
            }""")

            page.goto(f"{base}/pages/teacher/teacher-exams.html", wait_until="networkidle", timeout=30000)
            page.wait_for_selector("#examScheduleContainer .exam-date-row", timeout=15000)
            page.wait_for_timeout(200)

            # Closed state check
            closed = page.evaluate("""() => ({
                overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
                calW: document.getElementById('examsWorkspace').getBoundingClientRect().width,
                panelHidden: document.getElementById('examEditorPanel').classList.contains('hidden')
            })""")
            check(f"{w}px closed no overflow", not closed["overflowX"], str(closed))
            check(f"{w}px panel hidden by default", closed["panelHidden"])

            # Ensure we are on a month with a published exam (Dec 2026 has World History published)
            has_card = page.locator("#examScheduleContainer .exam-card").count() > 0
            if not has_card:
                dec_btn = page.locator(".exam-month-pill", has_text="Dec")
                if dec_btn.count():
                    dec_btn.first.click()
                    page.wait_for_timeout(250)

            # Open Published exam
            page.locator("#examScheduleContainer .exam-card").first.click()
            page.wait_for_selector("#examEditorPanel.panel-open:not(.panel-hidden-init)", timeout=5000)
            page.wait_for_timeout(260)

            pub = page.evaluate("""() => {
                const panel = document.getElementById('examEditorPanel');
                const header = panel.querySelector('.exed-header');
                const body = panel.querySelector('.exed-body');
                const footer = panel.querySelector('.exed-footer');
                const detail = document.getElementById('examDetailView');
                const formView = document.getElementById('examFormView');
                const title = document.getElementById('examEditorTitle');
                const badge = document.querySelector('#exedHeaderBadge .status-badge');
                const backBtn = panel.querySelector('.exed-back-btn');
                const closeBtn = panel.querySelector('.exed-close-btn');
                const cal = document.getElementById('examsWorkspace');
                const mobNav = document.querySelector('#mobBottomNav, .mob-bottom-nav, .ngis-bottom-nav');
                const visibleBtns = Array.from(footer.querySelectorAll('button')).filter(b => getComputedStyle(b).display !== 'none');
                const disabledViewOnly = visibleBtns.filter(b => /view only/i.test(b.textContent || ''));
                const pStyle = getComputedStyle(panel);
                const toBox = el => el ? el.getBoundingClientRect().toJSON() : null;
                return {
                    overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
                    flexDir: pStyle.flexDirection,
                    panelBox: toBox(panel),
                    headerBox: toBox(header),
                    bodyBox: toBox(body),
                    footerBox: toBox(footer),
                    calBox: toBox(cal),
                    titleBox: toBox(title),
                    badgeBox: toBox(badge),
                    detailVisible: !detail.classList.contains('hidden'),
                    formHidden: formView.classList.contains('hidden'),
                    reqNotesVisible: Array.from(panel.querySelectorAll('.ngis-form-required-note')).filter(n => n.offsetParent !== null).length,
                    disabledViewOnlyCount: disabledViewOnly.length,
                    visibleFooterBtnTexts: visibleBtns.map(b => b.textContent.trim()),
                    backVisible: backBtn && getComputedStyle(backBtn).display !== 'none',
                    closeVisible: closeBtn && getComputedStyle(closeBtn).display !== 'none',
                    deptText: document.getElementById('exdetDepartment')?.textContent?.trim(),
                    classPills: document.querySelectorAll('#exdetClasses .exed-class-pill').length,
                    mobNavHidden: !mobNav || getComputedStyle(mobNav).display === 'none',
                    bodyLocked: document.body.classList.contains('exed-mobile-open')
                };
            }""")

            check(f"{w}px published flex-direction column", pub["flexDir"] == "column", pub["flexDir"])
            check(f"{w}px published header above body above footer",
                  pub["headerBox"]["bottom"] <= pub["bodyBox"]["top"] + 2 and pub["bodyBox"]["bottom"] <= pub["footerBox"]["top"] + 2,
                  f"h={pub['headerBox']} b={pub['bodyBox']} f={pub['footerBox']}")
            check(f"{w}px published read-only detail shown, form hidden", pub["detailVisible"] and pub["formHidden"])
            check(f"{w}px published zero View Only buttons", pub["disabledViewOnlyCount"] == 0, str(pub["visibleFooterBtnTexts"]))
            check(f"{w}px published zero required notes", pub["reqNotesVisible"] == 0)
            check(f"{w}px published department populated", bool(pub["deptText"] and pub["deptText"] != "—"), str(pub["deptText"]))
            check(f"{w}px published class pills present", pub["classPills"] >= 1)
            check(f"{w}px published no overflow", not pub["overflowX"])
            if pub["titleBox"] and pub["badgeBox"]:
                check(f"{w}px published status badge no overlap with title", not rect_overlaps(pub["titleBox"], pub["badgeBox"]))

            if w >= 1280:
                pw = pub["panelBox"]["width"]
                check(f"{w}px desktop panel width 420-480", 418 <= pw <= 482, f"width={pw}")
                check(f"{w}px desktop calendar and panel non-overlapping", not rect_overlaps(pub["calBox"], pub["panelBox"]))
                check(f"{w}px desktop close visible, back hidden", pub["closeVisible"] and not pub["backVisible"])
            elif w >= 1024:
                check(f"{w}px tablet/compact drawer close visible", pub["closeVisible"] and not pub["backVisible"])
                check(f"{w}px tablet/compact drawer body locked", pub["bodyLocked"])
            else:
                check(f"{w}px mobile full-screen width", abs(pub["panelBox"]["width"] - w) <= 2, f"pw={pub['panelBox']['width']} w={w}")
                check(f"{w}px mobile single Back action (Close hidden)", pub["backVisible"] and not pub["closeVisible"])
                check(f"{w}px mobile bottom nav hidden", pub["mobNavHidden"])
                check(f"{w}px mobile scroll locked", pub["bodyLocked"])

            if shot_dir and w in (1440, 1024, 375):
                page.screenshot(path=str(shot_dir / f"exams_published_{w}.png"))

            # Click Duplicate -> transitions cleanly to editable Create Examination form
            page.locator("#exedSecondaryBtn").click()
            page.wait_for_timeout(250)

            dup = page.evaluate("""() => {
                const panel = document.getElementById('examEditorPanel');
                const form = document.getElementById('examEditorForm');
                const titleInput = document.getElementById('exedTitle');
                const deptSel = document.getElementById('exedDepartment');
                const chip = document.querySelector('#exedClassList .exed-class-chip');
                const cb = chip ? chip.querySelector('input[type=checkbox]') : null;
                const span = chip ? chip.querySelector('span') : null;
                const reqNotes = Array.from(panel.querySelectorAll('.ngis-form-required-note')).filter(n => n.offsetParent !== null);
                return {
                    titleHeading: document.getElementById('examEditorTitle')?.textContent?.trim(),
                    formVisible: !document.getElementById('examFormView').classList.contains('hidden'),
                    detailHidden: document.getElementById('examDetailView').classList.contains('hidden'),
                    reqNoteCount: reqNotes.length,
                    inputHeight: titleInput ? titleInput.getBoundingClientRect().height : 0,
                    deptValue: deptSel ? deptSel.value : '',
                    chipDisplay: chip ? getComputedStyle(chip).display : '',
                    cbBox: cb ? cb.getBoundingClientRect().toJSON() : null,
                    spanBox: span ? span.getBoundingClientRect().toJSON() : null,
                    overflowX: document.documentElement.scrollWidth > window.innerWidth + 1
                };
            }""")
            check(f"{w}px duplicate opens Create form", dup["titleHeading"] == "Create Examination" and dup["formVisible"] and dup["detailHidden"])
            check(f"{w}px zero required notes", dup["reqNoteCount"] == 0, f"count={dup['reqNoteCount']}")
            check(f"{w}px input height >= 44px", dup["inputHeight"] >= 43.5, f"h={dup['inputHeight']}")
            check(f"{w}px duplicate preserves department", bool(dup["deptValue"]))
            check(f"{w}px class chip flex layout", dup["chipDisplay"] in ("flex", "inline-flex"), dup["chipDisplay"])
            if dup["cbBox"] and dup["spanBox"]:
                check(f"{w}px class checkbox no overlap with text", not rect_overlaps(dup["cbBox"], dup["spanBox"]),
                      f"cb={dup['cbBox']} span={dup['spanBox']}")
            check(f"{w}px form no overflow", not dup["overflowX"])

            if shot_dir and w in (1440, 375):
                page.screenshot(path=str(shot_dir / f"exams_form_{w}.png"))

            # Close panel cleanly and verify calendar restores full width & scroll lock clears
            page.evaluate("window.closeExamEditor(true)")
            page.wait_for_timeout(280)
            after_close = page.evaluate("""() => ({
                panelHidden: document.getElementById('examEditorPanel').classList.contains('hidden'),
                calW: document.getElementById('examsWorkspace').getBoundingClientRect().width,
                bodyLocked: document.body.classList.contains('exed-mobile-open'),
                backdropOpen: document.getElementById('examPanelBackdrop').classList.contains('is-open')
            })""")
            check(f"{w}px close hides panel and unlocks scroll",
                  after_close["panelHidden"] and not after_close["bodyLocked"] and not after_close["backdropOpen"])
            if w >= 1280:
                check(f"{w}px calendar expands back to full width", abs(after_close["calW"] - closed["calW"]) <= 4,
                      f"before={closed['calW']} after={after_close['calW']}")

            check(f"{w}px zero console/page errors", len(errs) == 0, str(errs[:3]))
            ctx.close()

        # ── 2. Editable existing exam (Draft & Needs Correction in July 2026) + interruptible animation ──
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.add_init_script("""() => {
            localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
            localStorage.setItem('ngis_demo_mode', '0');
            localStorage.setItem('ngis_user', JSON.stringify({id: 'TCH-2024-042', name: 'Dr. Sarah Jenkins', role: 'teacher'}));
        }""")
        page.goto(f"{base}/pages/teacher/teacher-exams.html", wait_until="networkidle", timeout=30000)
        page.wait_for_selector(".exam-month-pill", timeout=15000)
        page.locator(".exam-month-pill", has_text="Jul").first.click()
        page.wait_for_timeout(300)

        draft_card = page.locator("#examScheduleContainer .exam-card", has_text="Chemistry Practicum")
        if draft_card.count():
            draft_card.first.click()
            page.wait_for_timeout(260)
            draft_state = page.evaluate("""() => ({
                title: document.getElementById('examEditorTitle')?.textContent?.trim(),
                badge: document.querySelector('#exedHeaderBadge')?.textContent?.trim(),
                formVisible: !document.getElementById('examFormView').classList.contains('hidden'),
                submitVisible: !document.getElementById('exedSubmitBtn').classList.contains('hidden'),
                draftVisible: !document.getElementById('exedDraftBtn').classList.contains('hidden'),
                draftText: document.getElementById('exedDraftText')?.textContent?.trim(),
                dangerVisible: !document.getElementById('exedDangerBtn').classList.contains('hidden')
            })""")
            check("Draft exam opens editable Edit Examination form",
                  draft_state["title"] == "Edit Examination" and draft_state["badge"] == "Draft"
                  and draft_state["formVisible"] and draft_state["submitVisible"]
                  and draft_state["draftVisible"] and draft_state["draftText"] == "Save Changes"
                  and draft_state["dangerVisible"],
                  str(draft_state))

            # Rapid interruptible close -> reopen
            page.evaluate("window.closeExamEditor(true); window.openExamEditor('create');")
            page.wait_for_timeout(320)
            reopened = page.evaluate("""() => ({
                open: document.getElementById('examEditorPanel').classList.contains('panel-open') && !document.getElementById('examEditorPanel').classList.contains('hidden'),
                title: document.getElementById('examEditorTitle')?.textContent?.trim()
            })""")
            check("Interruptible close->reopen stays open in Create mode",
                  reopened["open"] and reopened["title"] == "Create Examination", str(reopened))
        ctx.close()

        # ── 3. Smoke check related portal exam pages (no regressions) ──
        for rel_path in (
            "/pages/student/student-exams.html",
            "/pages/admin/admin-exams.html",
            "/pages/principal/principal-exams.html",
        ):
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            rerrs = []
            page.on("pageerror", lambda e: rerrs.append(str(e)))
            page.goto(f"{base}{rel_path}", wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(300)
            ov = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            check(f"Related page {rel_path} zero errors & no overflow", not rerrs and not ov, f"errs={rerrs} ov={ov}")
            ctx.close()

        browser.close()

    print(f"\nSUMMARY: {passed} passed, {len(failures)} failed")
    return 0 if not failures else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:3000")
    parser.add_argument("--shots", default="")
    args = parser.parse_args()
    shot_path = Path(args.shots) if args.shots else None
    if shot_path:
        shot_path.mkdir(parents=True, exist_ok=True)
    raise SystemExit(run_suite(args.base, shot_path))
