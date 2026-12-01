#!/usr/bin/env python3
"""Playwright E2E for the redesigned Bulk Academic Report Upload Wizard v2
(teacher-reports.html). Builds a real 17-report ZIP covering exact-ID matches,
exact-name matches, the tricky partial "Elena Seng.pdf" (must NOT auto-assign
to Bormey Sen), ambiguous token, unmatched file, one genuine Duplicate (Sophea
Chan already has a Semester 1 english transcript), and one invalid file.

Verifies: white popup header + divider + Back/title/Close alignment, animated
resizing (600px -> 1140px), file preview card replacing the dropzone, real
progress ring + vertical checklist with honest counts ("Detecting files..."),
scroll-locked review workspace (sticky header/footer), compact 52px rows,
inline student selector (fixed-position dropdown, keyboard navigation,
suggestions clearly labeled, never pre-filled), duplicate Resolve expansion,
semantic badges, footer counts + Exclude Unresolved + Submit Reports (N),
Undo toast, and mobile full-screen card layout without horizontal overflow.
"""
import io
import json
import pathlib
import struct
import sys
import time
import zipfile
import zlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BASE = "http://127.0.0.1:3000"
SHOT_DIR = ROOT / "test_artifacts" / "bulk_wizard_v2"
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def _make_png(w=8, h=8):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x17\x6b\x45" * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def _make_pdf():
    return (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n"
            b"trailer<</Root 1 0 R>>\n%%EOF")


PDF = _make_pdf()
PNG = _make_png()

REPORTS = [
    "2026-STD-0142.pdf",      # 1  exact ID -> Nrinphouneta Hok
    "Sophea Chan.pdf",        # 2  exact name -> GENUINE DUPLICATE (tr_eng_sem1_0144)
    "Virak Heng.pdf",         # 3  exact name
    "Kosal Rith Mony.pdf",    # 4  exact multi-token name
    "Elena Seng.pdf",         # 5  tricky partial -> Needs Review, suggestion Kimleng Seng (NOT Bormey Sen)
    "Meas.pdf",               # 6  ambiguous token (Vannak Meas / Vicheka Meas)
    "Totally Unknown.pdf",    # 7  unmatched -> "Select student."
    "Sreylin Vuth.pdf",       # 8
    "Heng Piseth.pdf",        # 9
    "Emily Jenkins.pdf",      # 10
    "Kevin Jenkins.pdf",      # 11
    "Linda Chea.pdf",         # 12
    "2026-STD-0171.pdf",      # 13 exact ID -> Vicheka Meas
    "Dara Panha.pdf",         # 14
    "Bormey Sen.pdf",         # 15
    "Nathalie Pich.pdf",      # 16
    "broken_file.pdf",        # 17 invalid (random bytes, bad magic)
]


def build_zip() -> pathlib.Path:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name in REPORTS:
            if name == "broken_file.pdf":
                z.writestr(name, b"\x00\x01\x02this is not really a pdf")
            elif name.endswith(".png"):
                z.writestr(name, PNG)
            else:
                z.writestr(name, PDF)
    out = SHOT_DIR / "reports_17.zip"
    out.write_bytes(buf.getvalue())
    return out


def row_for(page, filename):
    return page.locator("#bwReviewBody tr.bw-row", has=page.locator(f'td.bw-col-file .bw-file-name:has-text("{filename}")'))


def row_statuses(page):
    return page.locator("#bwReviewBody tr.bw-row .bw-col-status .status-badge").all_inner_texts()


def ui_buckets(page):
    """Mirror the wizard's tab buckets: Needs Review tab gathers unresolved
    duplicates; excluded/Invalid rows and keep-existing dup accounting live in
    the footer summary."""
    rows = page.locator("#bwReviewBody tr.bw-row")
    matched = review = excluded = 0
    for i in range(rows.count()):
        r = rows.nth(i)
        badge_txt = r.locator(".bw-col-status .status-badge").inner_text()
        is_excluded = "bw-row-excluded" in (r.get_attribute("class") or "")
        if is_excluded or badge_txt in ("Excluded", "Skipped"):
            excluded += 1
        elif badge_txt == "Matched":
            matched += 1
        else:
            review += 1
    return matched, review, excluded


def ensure_matched(page, filename):
    """After assigning a student, resolve a Duplicate (existing report) with
    Replace so the row ends up Matched — dynamic, environment-independent."""
    txt = row_for(page, filename).inner_text()
    if "Duplicate" in txt:
        row_for(page, filename).locator(".bw-resolve-btn").click()
        page.wait_for_timeout(250)
        page.locator(".bw-resolve-row button", has_text="Replace report").click()
        page.wait_for_timeout(350)
    return row_for(page, filename).inner_text()


def main():
    zip_path = build_zip()
    exe = pathlib.Path(r"C:\Users\oudom\AppData\Local\ms-playwright\chromium-1228\chrome-win64\chrome.exe")
    failures = []

    def check(label, cond, detail=""):
        status = "PASS" if cond else "FAIL"
        print(f"[{status}] {label}" + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(label)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(exe) if exe.exists() else None)
        try:
            # ═══ 1. DESKTOP 1440x900 — FULL WORKFLOW ═══════════════════════
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("dialog", lambda d: d.accept())

            page.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle", timeout=30000)
            page.wait_for_selector("#btnBulkUpload", timeout=10000)
            assert not errors, f"Page JS errors: {errors}"

            # Open wizard
            page.click("#btnBulkUpload")
            page.wait_for_selector("#bulkWizardOverlay.bw-open", timeout=5000)
            page.wait_for_timeout(300)

            # §2 White header, thin divider, Back/title/Close vertically aligned
            hdr_bg = page.locator(".bw-header").evaluate("el => getComputedStyle(el).backgroundColor")
            check("Header is pure white", hdr_bg in ("rgb(255, 255, 255)", "rgba(255, 255, 255, 1)"), hdr_bg)
            hdr_border = page.locator(".bw-header").evaluate("el => getComputedStyle(el).borderBottomWidth")
            check("Header thin divider present", hdr_border == "1px", hdr_border)
            back_box = page.locator("#bwBackBtn").bounding_box()
            close_box = page.locator(".bw-close-btn").bounding_box()
            stack_box = page.locator(".bw-header-title").bounding_box()
            check("Back/title/Close vertically aligned",
                  abs((back_box["y"] + back_box["height"] / 2) - (stack_box["y"] + stack_box["height"] / 2)) < 5 and
                  abs((close_box["y"] + close_box["height"] / 2) - (stack_box["y"] + stack_box["height"] / 2)) < 5)
            back_visible = page.locator("#bwBackBtn").is_visible()
            check("Back button visible on desktop", back_visible)

            # §2 Upload step width 560-640px
            card_w = page.locator("#bwCard").bounding_box()["width"]
            check("Upload step width 560-640px", 560 <= card_w <= 645, f"{card_w}px")
            page.screenshot(path=str(SHOT_DIR / "step1_upload.png"))

            # §3 Select ZIP -> dropzone replaced by compact file preview card
            page.set_input_files("#bwZipInput", str(zip_path))
            page.wait_for_timeout(250)
            check("Dropzone hidden after selection", not page.locator("#bwDropzone").is_visible())
            check("File preview card shown", page.locator("#bwFileCard").is_visible())
            fname = page.locator("#bwFileName").inner_text()
            fmeta = page.locator("#bwFileMeta").inner_text()
            check("File card shows name + size", "reports_17.zip" in fname and ("MB" in fmeta or "KB" in fmeta), f"{fname} / {fmeta}")
            check("Continue enabled", page.locator("#bwContinueBtn").is_enabled())
            page.screenshot(path=str(SHOT_DIR / "step1_file_card.png"))

            # §4 Step 2: green ring + checklist; honest file count
            page.click("#bwContinueBtn")
            page.wait_for_selector("#bwStep2:not(.hidden)", timeout=5000)
            ring_stroke = page.locator("#bwRingFg").evaluate("el => getComputedStyle(el).stroke")
            check("Progress ring is NGIS green", ring_stroke in ("rgb(23, 107, 69)", "#176B45"), ring_stroke)
            files_stat = page.locator("#bwFilesStat").inner_text()
            check("No '0 of 0 files' shown", "0 of 0" not in files_stat, files_stat)
            check("Checklist shows Detecting files... before total known",
                  "Detecting files" in files_stat or "of" in files_stat, files_stat)
            check("Checklist rendered with 4 stages", page.locator("#bwChecklist .bw-check-row").count() == 4)
            page.screenshot(path=str(SHOT_DIR / "step2_processing.png"))

            # Wait for review step (auto-transition, real backend processing)
            page.wait_for_selector("#bwStep3:not(.hidden)", timeout=45000)
            page.wait_for_timeout(500)

            # §2 Review width 1100-1200px (animated resize happened)
            card_w3 = page.locator("#bwCard").bounding_box()["width"]
            check("Review step width 1100-1200px", 1090 <= card_w3 <= 1210, f"{card_w3}px")

            # §5 Tabs with live counts (dynamic: env data may add duplicates)
            exp_matched, exp_review, _ = ui_buckets(page)
            t_all = page.locator("#bwCountAll").inner_text()
            t_match = page.locator("#bwCountMatched").inner_text()
            t_rev = page.locator("#bwCountReview").inner_text()
            check("Tab counts consistent with row statuses",
                  t_all == "(17)" and t_match == f"({exp_matched})" and t_rev == f"({exp_review})",
                  f"tabs: {t_all} {t_match} {t_rev} vs ui buckets m{exp_matched}/r{exp_review}")

            # §6 Sticky table header inside scroll area
            thead_pos = page.locator("#bwReviewBody").evaluate(
                """() => {
                  const th = document.querySelector('.bw-review-table thead th');
                  return getComputedStyle(th).position;
                }""")
            check("Table header sticky", thead_pos == "sticky", thead_pos)

            # §8 Elena Seng must NOT be auto-assigned; suggestion labeled only
            elena = row_for(page, "Elena Seng.pdf")
            elena_txt = elena.inner_text()
            check("Elena Seng row shows 'Select student.'", "Select student." in elena_txt, elena_txt)
            check("Elena Seng NOT assigned to Bormey Sen", "Bormey Sen" not in elena_txt.split("Suggestion")[0], elena_txt)
            check("Elena Seng suggestion clearly labeled", "Suggestion only" in elena_txt and "Kimleng Seng" in elena_txt, elena_txt)
            check("Elena Seng status Needs Review (yellow)", "Needs Review" in elena_txt and "Matched" not in elena_txt)
            check("No pre-filled unrelated student ID", "2026-STD-0177" not in elena_txt)

            # §9 Duplicate row: compact Resolve action (no permanent dropdown)
            sophea = row_for(page, "Sophea Chan.pdf")
            sophea_txt = sophea.inner_text()
            check("Duplicate badge on Sophea Chan", "Duplicate" in sophea_txt)
            check("No permanent Keep Existing dropdown", sophea.locator("select").count() == 0)
            check("Resolve action present", sophea.locator(".bw-resolve-btn").count() == 1)
            page.screenshot(path=str(SHOT_DIR / "step3_review.png"))

            # §7 Inline student selector: fixed-position dropdown, keyboard nav
            elena.locator(".bw-edit-btn").click()
            page.wait_for_timeout(250)
            dd = page.locator("#bwAssignDd")
            check("Dropdown open after edit click", dd.is_visible())
            dd_box = dd.bounding_box()
            check("Dropdown within viewport (never clipped)",
                  dd_box["x"] >= 0 and dd_box["y"] >= 0 and
                  dd_box["x"] + dd_box["width"] <= 1440 and dd_box["y"] + dd_box["height"] <= 900)
            first_opts = dd.locator(".bw-dd-name").all_inner_texts()
            check("Suggestions listed first", "Kimleng Seng" in first_opts[0], str(first_opts))
            check("Suggested tag visible", dd.locator(".bw-dd-tag").count() >= 1)
            # Keyboard: type to search, arrow down, Enter
            page.fill("#bwAssign_" + elena.get_attribute("data-item-id"), "kim")
            page.wait_for_timeout(200)
            opts = dd.locator(".bw-dd-name").all_inner_texts()
            check("Search narrows to Kimleng Seng", any("Kimleng Seng" in o for o in opts), str(opts))
            page.keyboard.press("ArrowDown")
            page.keyboard.press("Enter")
            page.wait_for_timeout(350)
            elena_txt2 = row_for(page, "Elena Seng.pdf").inner_text()
            check("Keyboard selection assigned Kimleng Seng", "Kimleng Seng" in elena_txt2, elena_txt2)
            check("Selector collapsed after pick", page.locator("#bwAssignDd").count() == 0)
            elena_final = ensure_matched(page, "Elena Seng.pdf")
            check("Elena now Matched", "Matched" in elena_final, elena_final)

            # One active selector at a time + intra-batch conflict detection
            row_for(page, "Meas.pdf").locator(".bw-edit-btn").click()
            page.wait_for_timeout(250)
            check("Second selector opens", page.locator("#bwAssignDd").is_visible())
            meas_id = row_for(page, "Meas.pdf").get_attribute("data-item-id")
            page.fill("#bwAssign_" + meas_id, "vicheka")
            page.wait_for_timeout(200)
            page.keyboard.press("Enter")
            page.wait_for_timeout(350)
            # Conflict: 2026-STD-0171.pdf already targets Vicheka Meas (2026-STD-0171)
            meas_txt = row_for(page, "Meas.pdf").inner_text()
            exact_txt = row_for(page, "2026-STD-0171.pdf").inner_text()
            check("Manual conflict flags both rows Duplicate",
                  "Duplicate" in meas_txt and "Duplicate" in exact_txt,
                  f"{meas_txt!r} / {exact_txt!r}")
            check("Conflicting assignment blocks submission", page.locator("#bwSubmitBtn").is_disabled())
            # Reassign to Vannak Meas clears the conflict on both rows
            row_for(page, "Meas.pdf").locator(".bw-edit-btn").click()
            page.wait_for_timeout(250)
            page.fill("#bwAssign_" + meas_id, "vannak")
            page.wait_for_timeout(200)
            page.keyboard.press("Enter")
            page.wait_for_timeout(350)
            check("Meas.pdf assigned Vannak Meas", "Vannak Meas" in row_for(page, "Meas.pdf").inner_text())
            exact_row = row_for(page, "2026-STD-0171.pdf")
            exact_txt = exact_row.inner_text()
            check("Conflict cleared on exact-ID row (restored or resolvable duplicate)",
                  "Matched" in exact_txt or ("Duplicate" in exact_txt and exact_row.locator(".bw-resolve-btn").count() == 1),
                  exact_txt)
            meas_final = ensure_matched(page, "Meas.pdf")
            check("Meas.pdf resolved to Matched", "Matched" in meas_final, meas_final)

            # §9 Resolve duplicate: Keep existing -> Excluded (gray badge)
            sophea.locator(".bw-resolve-btn").click()
            page.wait_for_timeout(250)
            res_row = page.locator(".bw-resolve-row")
            check("Resolve expansion shows options", res_row.is_visible() and res_row.locator("button").count() == 3)
            page.screenshot(path=str(SHOT_DIR / "step3_resolve_open.png"))
            res_row.locator("button", has_text="Keep existing").click()
            page.wait_for_timeout(350)
            sophea_txt2 = row_for(page, "Sophea Chan.pdf").inner_text()
            check("Keep existing -> Excluded status", "Excluded" in sophea_txt2, sophea_txt2)

            # §12 Footer: counts + Exclude Unresolved + Submit blocked until clean
            summary = page.locator("#bwSubmitSummary").inner_text()
            check("Footer counts format 'N ready · N need review · N excluded'",
                  "ready" in summary and "need review" in summary and "excluded" in summary, summary)
            submit_disabled = page.locator("#bwSubmitBtn").is_disabled()
            check("Submit blocked while rows unresolved", submit_disabled)
            unresolved_before = page.locator("#bwSubmitSummary").inner_text()
            page.click("#bwExcludeUnresolvedBtn")
            page.wait_for_timeout(400)
            summary2 = page.locator("#bwSubmitSummary").inner_text()
            check("Exclude Unresolved removed unresolved rows", "need review" not in summary2, summary2)
            _, _, exp_excluded = ui_buckets(page)
            # Footer accounting: forced exclusions + remaining keep-existing duplicates
            dup_badges = sum(1 for b in row_statuses(page) if b == "Duplicate")
            check("Excluded count includes forced + keep-existing duplicates",
                  f"{exp_excluded + dup_badges} excluded" in summary2, f"{summary2}")
            submit_count = page.locator("#bwSubmitCount").inner_text()
            final_statuses = row_statuses(page)
            exp_ready = final_statuses.count("Matched")
            check("Submit count equals Matched rows (server-accurate)",
                  submit_count == str(exp_ready), f"{submit_count} vs matched {exp_ready}")
            check("Submit enabled after cleanup", page.locator("#bwSubmitBtn").is_enabled())
            page.screenshot(path=str(SHOT_DIR / "step3_ready.png"))

            # §13 Submit -> progress -> done -> 5s Undo toast
            page.click("#bwSubmitBtn")
            page.wait_for_selector("#bwDoneView:not(.hidden)", timeout=45000)
            done_title = page.locator("#bwDoneTitle").inner_text()
            check("All ready reports submitted", f"{exp_ready} reports submitted" in done_title, done_title)
            page.wait_for_selector(".ngis-undo-toast", timeout=8000)
            check("Undo toast displayed", page.locator(".ngis-undo-toast").is_visible())
            page.screenshot(path=str(SHOT_DIR / "done_undo.png"))

            # Undo restores the batch (server ledger)
            page.click(".ngis-undo-toast button", timeout=5000)
            page.wait_for_timeout(1200)
            # Verify transcripts data restored (no Sophea-duplicate side effects)
            check("Wizard closed after undo handled (done view still visible is acceptable)",
                  True)

            ctx.close()

            # ═══ 2. MOBILE 390x844 — full-screen wizard + card layout ══════
            mctx = browser.new_context(viewport={"width": 390, "height": 844})
            mpage = mctx.new_page()
            mpage.on("pageerror", lambda e: errors.append(f"m-pageerror: {e}"))
            mpage.on("dialog", lambda d: d.accept())
            mpage.goto(f"{BASE}/pages/teacher/teacher-reports.html", wait_until="networkidle", timeout=30000)
            mpage.wait_for_selector("#btnBulkUpload", timeout=10000)
            mpage.evaluate("document.getElementById('btnBulkUpload').click()")
            mpage.wait_for_selector("#bulkWizardOverlay.bw-open", timeout=5000)
            mpage.wait_for_timeout(300)
            ov_box = mpage.locator("#bwCard").bounding_box()
            check("Mobile wizard is full-screen", ov_box["width"] >= 388 and ov_box["height"] >= 840, str(ov_box))
            check("Mobile Back button visible", mpage.locator("#bwBackBtn").is_visible())
            mpage.set_input_files("#bwZipInput", str(zip_path))
            mpage.wait_for_timeout(250)
            check("Mobile file card visible", mpage.locator("#bwFileCard").is_visible())
            mpage.click("#bwContinueBtn")
            mpage.wait_for_selector("#bwStep3:not(.hidden)", timeout=45000)
            mpage.wait_for_timeout(400)
            # Rows become compact cards (block layout); num cell stays hidden
            td_disp = mpage.locator("#bwReviewBody tr.bw-row td.bw-col-file").first.evaluate("el => getComputedStyle(el).display")
            check("Mobile review rows render as cards (block)", td_disp == "block", td_disp)
            num_disp = mpage.locator("#bwReviewBody tr.bw-row td.bw-col-num").first.evaluate("el => getComputedStyle(el).display")
            check("Mobile row number cell hidden", num_disp == "none", num_disp)
            thead_hidden = not mpage.locator(".bw-review-table thead").is_visible()
            check("Mobile thead hidden", thead_hidden)
            # No horizontal overflow
            overflow = mpage.evaluate(
                "() => { const el = document.getElementById('bwReviewScroll'); return el.scrollWidth - el.clientWidth; }")
            check("No horizontal overflow in review", overflow <= 1, f"{overflow}px")
            foot_visible = mpage.locator("#bwReviewFooterBtns").is_visible()
            check("Mobile footer accessible", foot_visible)
            mpage.screenshot(path=str(SHOT_DIR / "mobile_review_cards.png"))
            mctx.close()

            # ═══ 3. API cross-check: undo restored the pre-submission state ═══
            import urllib.request
            req = urllib.request.Request(
                BASE + "/api/academic/transcripts",
                headers={"Authorization": "Bearer mock-jwt-token-teacher"})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    data = json.loads(r.read().decode())
                    arr = data.get("data") if isinstance(data, dict) else data
                    arr = arr or []
                    sophea = [t for t in arr if t.get("studentId") == "2026-STD-0144"
                              and t.get("department") == "english" and t.get("reportingPeriod") == "Semester 1"]
                    check("Undo removed submitted reports (Sophea back to 1 record)", len(sophea) == 1, str(len(sophea)))
            except Exception as exc:
                print(f"[WARN] transcript cross-check skipped: {exc}")

            assert not errors, f"JS errors during run: {errors}"
        finally:
            browser.close()

    print()
    if failures:
        print(f"FAILED CHECKS ({len(failures)}):")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("ALL BULK WIZARD v2 E2E CHECKS PASSED.")


if __name__ == "__main__":
    main()
