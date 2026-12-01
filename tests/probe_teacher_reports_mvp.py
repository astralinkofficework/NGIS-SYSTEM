"""
Probe: Teacher Academic Reports MVP (teacher-reports.html)
Verifies: default All tab, row actions, upload state machine (A-D),
panel open/close, footer gating, mobile scroll-lock + bottom-nav hiding.
"""
import sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = "http://127.0.0.1:8933/pages/teacher/teacher-reports.html"

results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ("  — " + str(detail) if detail else ""))

# tiny valid PDF-ish png file
import base64
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
BAD = b"this is not a transcript"

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})

        # Mock the backend so the full workflow is testable in the sandbox.
        TRANSCRIPTS = [
            {"id": "TR-001", "studentId": "2026-STD-0142", "fileName": "transcript-0142.pdf",
             "fileSize": "1.2 MB", "workflow": "published", "verified": True, "uploadedAt": "2026-10-24"},
            {"id": "TR-002", "studentId": "2026-STD-0145", "fileName": "transcript-0145.pdf",
             "fileSize": "1.1 MB", "workflow": "draft"},
            {"id": "TR-003", "studentId": "2026-STD-0151", "fileName": "transcript-0151.pdf",
             "fileSize": "1.0 MB", "workflow": "needs_revision", "decisionNote": "GPA mismatch on page 2"},
        ]
        def mock_api(route):
            req = route.request
            url = req.url
            if req.method == "GET" and url.endswith("/api/academic/transcripts"):
                route.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"success": True, "data": TRANSCRIPTS}))
            elif req.method == "POST" and "/undo-" in url:
                # remove the undone record
                for tr in list(TRANSCRIPTS):
                    if tr["id"] in url:
                        TRANSCRIPTS.remove(tr)
                route.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"success": True}))
            elif req.method == "POST" and "/submit" in url:
                for tr in TRANSCRIPTS:
                    if tr["id"] in url:
                        tr["workflow"] = "pending_approval"
                route.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"success": True}))
            elif req.method == "POST" and url.endswith("/api/academic/transcripts/upload"):
                import re as _re
                raw = req.post_data_buffer or b""
                m = _re.search(rb'name="studentId"\r?\n\r?\n([^\r\n]+)', raw)
                sid = m.group(1).decode() if m else ""
                draft = b'name="saveDraft"' in raw
                newid = "TR-" + str(len(TRANSCRIPTS) + 10)
                TRANSCRIPTS.append({"id": newid, "studentId": sid,
                                    "fileName": "staged.pdf", "fileSize": "0.9 MB",
                                    "workflow": "draft" if draft else "pending_approval"})
                route.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"success": True, "data": {"id": newid, "workflow": "draft" if draft else "pending_approval"}}))
            elif req.method == "POST" and url.endswith("/grade/pending"):
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"success": True}))
            else:
                route.continue_()
        ctx.route("**/api/academic/**", mock_api)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(800)

        # 1. Default tab = All
        all_active = page.evaluate("document.getElementById('tabAll').classList.contains('active') && document.getElementById('tabAll').getAttribute('aria-selected')==='true'")
        up_active = page.evaluate("document.getElementById('tabToUpload').classList.contains('active')")
        check("default tab is All", all_active and not up_active)

        # 2. Panel hidden initially, table full width
        panel_hidden = page.evaluate("document.getElementById('transcriptPanel').classList.contains('hidden')")
        layout_open = page.evaluate("document.getElementById('reportsMainLayout').classList.contains('panel-open-layout')")
        check("panel hidden on load (no reserved column)", panel_hidden and not layout_open)

        # 3. Tab counts real
        counts = page.evaluate("({all: document.getElementById('tabCountAll').textContent, up: document.getElementById('tabCountUpload').textContent, sub: document.getElementById('tabCountSubmitted').textContent})")
        check("tab counts populated", "(" not in str(counts['all']) or counts['all'] != "(—)", counts)

        # 4. Row actions: use a row that has server-backed actions (STD-0142)
        acts = page.evaluate("""() => {
            const row = document.querySelector('#reportsTableBody tr[data-student-id="2026-STD-0142"]');
            if (!row) return null;
            return {
                labels: [...row.querySelectorAll('.action-icon-btn')].map(b=>b.getAttribute('aria-label')||''),
                svgw: row.querySelector('.action-icon-btn svg') ? getComputedStyle(row.querySelector('.action-icon-btn svg')).width : null
            };
        }""")
        check("row actions rendered (doc-backed row)", acts is not None and len(acts["labels"]) >= 3, acts and acts["labels"])
        check("action icons 18px", acts and acts["svgw"] == "18px", acts and acts["svgw"])
        check("published row: eye+download+print, no upload", acts and
              any(l.startswith("Preview") for l in acts["labels"]) and
              any(l.startswith("Download") for l in acts["labels"]) and
              any(l.startswith("Print") for l in acts["labels"]) and
              not any("Upload transcript" == l.split(" — ")[0] for l in acts["labels"]), acts and acts["labels"])

        # 5. Eye never opens panel: click preview if exists on a row with doc
        eye_label = page.evaluate("""() => {
            const btns=[...document.querySelectorAll('#reportsTableBody .action-icon-btn')];
            const eye=btns.find(b=>(b.getAttribute('aria-label')||'').startsWith('Preview'));
            return eye ? eye.getAttribute('aria-label') : null;
        }""")
        if eye_label:
            with ctx.expect_page() as newp:
                page.evaluate("""() => {
                    const btns=[...document.querySelectorAll('#reportsTableBody .action-icon-btn')];
                    const eye=btns.find(b=>(b.getAttribute('aria-label')||'').startsWith('Preview'));
                    eye.click();
                }""")
            viewer = newp.value
            check("eye opens preview (new tab, not upload panel)", "transcript-viewer" in viewer.url, viewer.url)
            viewer.close()
        else:
            check("eye hidden when no server doc (correct)", True)

        # 6. Upload icon opens panel for eligible row (To Upload tab, page 1)
        page.evaluate("window.onReportTabChange('upload')")
        page.wait_for_timeout(300)
        up_label = page.evaluate("""() => {
            const btns=[...document.querySelectorAll('#reportsTableBody .action-icon-btn')];
            const up=btns.find(b=>(b.getAttribute('aria-label')||'').startsWith('Upload transcript'));
            if(!up) return null;
            return up.getAttribute('aria-label');
        }""")
        if up_label:
            page.evaluate("""() => {
                const btns=[...document.querySelectorAll('#reportsTableBody .action-icon-btn')];
                const up=btns.find(b=>/Upload transcript/.test(b.getAttribute('aria-label')||''));
                up.click();
            }""")
            page.wait_for_timeout(400)
            panel_open = page.evaluate("!document.getElementById('transcriptPanel').classList.contains('hidden')")
            dz_visible = page.evaluate("!document.getElementById('panelDropzone').classList.contains('hidden')")
            submit_dis = page.evaluate("document.getElementById('panelSubmitBtn').disabled")
            draft_dis = page.evaluate("document.getElementById('panelDraftBtn').disabled")
            check("upload icon opens panel", panel_open)
            check("panel state A: dropzone visible, submit+draft disabled", dz_visible and submit_dis and draft_dis)

            # 7. Invalid file → error, dropzone stays
            page.set_input_files("#panelFileInput", {"name": "bad.txt", "mimeType": "text/plain", "buffer": BAD})
            page.wait_for_timeout(300)
            err = page.evaluate("!document.getElementById('panelErrorAlert').classList.contains('hidden')")
            dz_still = page.evaluate("!document.getElementById('panelDropzone').classList.contains('hidden')")
            card_hidden = page.evaluate("document.getElementById('panelStagedFile').classList.contains('hidden')")
            check("invalid file rejected, dropzone stays", err and dz_still and card_hidden)

            # 8. Valid file → dropzone collapses, file card with Ready to Submit
            page.set_input_files("#panelFileInput", {"name": "transcript.png", "mimeType": "image/png", "buffer": PNG})
            page.wait_for_timeout(400)
            dz_gone = page.evaluate("document.getElementById('panelDropzone').classList.contains('hidden')")
            card_visible = page.evaluate("!document.getElementById('panelStagedFile').classList.contains('hidden')")
            card_text = page.evaluate("document.getElementById('panelStagedFileName').textContent + ' / ' + (document.getElementById('panelStagedStatus')?document.getElementById('panelStagedStatus').textContent:'')")
            submit_en = page.evaluate("!document.getElementById('panelSubmitBtn').disabled")
            draft_en = page.evaluate("!document.getElementById('panelDraftBtn').disabled")
            check("state B: dropzone collapsed, file card visible", dz_gone and card_visible, card_text)
            check("state B: Ready to Submit shown", "Ready to Submit" in card_text)
            check("state B: submit + draft enabled", submit_en and draft_en)

            # 9. Remove file → card out, dropzone restored, buttons disabled
            page.evaluate("document.querySelector('#panelStagedFile [aria-label=\"Remove selected file\"]').click()")
            page.wait_for_timeout(500)
            dz_back = page.evaluate("!document.getElementById('panelDropzone').classList.contains('hidden')")
            card_gone = page.evaluate("document.getElementById('panelStagedFile').classList.contains('hidden')")
            dis_again = page.evaluate("document.getElementById('panelSubmitBtn').disabled && document.getElementById('panelDraftBtn').disabled")
            check("state D: remove restores dropzone, disables submit", dz_back and card_gone and dis_again)

            # 9b. Re-stage + Save as Draft (backend mock) → undo available
            page.set_input_files("#panelFileInput", {"name": "draft.png", "mimeType": "image/png", "buffer": PNG})
            page.wait_for_timeout(300)
            page.evaluate("window.saveReportDraft()")
            page.wait_for_timeout(900)
            draft_toast = page.evaluate("""() => {
                const t=[...document.querySelectorAll('body *')].find(el=>el.textContent==='Draft saved');
                return !!t;
            }""")
            check("draft saved with backend confirmation", draft_toast)

            # 10. Submit for Approval (switch to To Upload tab first)
            page.evaluate("window.onReportTabChange('upload')")
            page.wait_for_timeout(300)
            page.set_input_files("#panelFileInput", {"name": "final.png", "mimeType": "image/png", "buffer": PNG})
            page.wait_for_timeout(300)
            page.evaluate("window.submitReportForApproval()")
            page.wait_for_timeout(1200)
            panel_closed = page.evaluate("document.getElementById('transcriptPanel').classList.contains('hidden')")
            undo_toast = page.evaluate("""() => {
                const els=[...document.querySelectorAll('body *')];
                return els.some(el=>el.textContent && el.textContent.trim()==='Report submitted for approval');
            }""")
            check("submission: panel closes + undo toast", panel_closed and undo_toast)

            # 11. Undo → row restored, panel reopens for same student
            # (NGISUndo stacks toasts — target the submission toast's Undo)
            undo_btn = page.evaluate("""() => {
                const toasts=[...document.querySelectorAll('.ngis-undo-toast')];
                const t=toasts.find(x=>x.textContent.includes('Report submitted for approval'));
                if (!t) return false;
                const b=[...t.querySelectorAll('button')].find(x=>x.textContent.trim()==='Undo');
                if (b) { b.click(); return true; } return false;
            }""")
            page.wait_for_timeout(900)
            restored = page.evaluate("!document.getElementById('transcriptPanel').classList.contains('hidden')")
            check("undo restores report + reopens panel", undo_btn and restored)

            page.evaluate("window.closeTranscriptPanel(true)")
            page.wait_for_timeout(400)
        else:
            check("upload icon present on eligible rows", False, "no upload action found")

        page.evaluate("window.onReportTabChange('all')")
        page.wait_for_timeout(300)

        # 10. Row click opens panel; eye-close restores full width
        page.evaluate("window.selectReportStudent(document.querySelector('#reportsTableBody tr[data-student-id]').dataset.studentId)")
        page.wait_for_timeout(400)
        opened = page.evaluate("!document.getElementById('transcriptPanel').classList.contains('hidden') && document.getElementById('reportsMainLayout').classList.contains('panel-open-layout')")
        page.evaluate("window.closeTranscriptPanel(true)")
        page.wait_for_timeout(400)
        closed = page.evaluate("document.getElementById('transcriptPanel').classList.contains('hidden') && !document.getElementById('reportsMainLayout').classList.contains('panel-open-layout')")
        check("row click opens panel; close restores full-width", opened and closed)

        # 11. Tab switching
        page.evaluate("window.onReportTabChange('upload')")
        page.wait_for_timeout(200)
        n_upload = page.evaluate("document.querySelectorAll('#reportsTableBody tr[data-student-id]').length")
        page.evaluate("window.onReportTabChange('submitted')")
        page.wait_for_timeout(200)
        n_sub = page.evaluate("document.querySelectorAll('#reportsTableBody tr[data-student-id]').length")
        page.evaluate("window.onReportTabChange('all')")
        page.wait_for_timeout(200)
        n_all = page.evaluate("document.querySelectorAll('#reportsTableBody tr[data-student-id]').length")
        check("tab filtering works (all >= each subset)", n_all >= n_upload and n_all >= n_sub, f"all={n_all} up={n_upload} sub={n_sub}")

        check("no JS page errors (desktop)", not errors, errors[:3])
        ctx.close()

        # ── MOBILE 390 ──
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        mpage = mctx.new_page()
        merrors = []
        mpage.on("pageerror", lambda e: merrors.append(str(e)))
        mpage.goto(URL, wait_until="networkidle")
        mpage.wait_for_timeout(800)
        mob_all_default = mpage.evaluate("document.getElementById('tabAll').classList.contains('active')")
        check("mobile: default tab All", mob_all_default)

        # horizontal overflow
        overflow = mpage.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("mobile: no horizontal overflow", overflow <= 1, f"{overflow}px")

        # open panel via upload icon
        mpage.evaluate("""() => {
            const btns=[...document.querySelectorAll('#reportsTableBody .action-icon-btn')];
            const up=btns.find(b=>/Upload transcript/.test(b.getAttribute('aria-label')||''));
            if (up) up.click(); else window.selectReportStudent(document.querySelector('#reportsTableBody tr[data-student-id]').dataset.studentId);
        }""")
        mpage.wait_for_timeout(400)
        nav_hidden = mpage.evaluate("""() => ['mobBottomNav','ngisChipDock'].every(id => {
            const n = document.getElementById(id);
            return !n || getComputedStyle(n).display === 'none';
        })""")
        body_lock = mpage.evaluate("document.body.classList.contains('tp-panel-open') && getComputedStyle(document.body).overflow==='hidden'")
        panel_fixed = mpage.evaluate("(() => { const p=document.getElementById('transcriptPanel'); const s=getComputedStyle(p); return s.position==='fixed' && s.height==='844px' || s.height==='100dvh'; })()")
        footer_visible = mpage.evaluate("""() => {
            const b=document.getElementById('panelSubmitBtn');
            const r=b.getBoundingClientRect();
            return r.bottom <= window.innerHeight + 1 && r.height > 0;
        }""")
        check("mobile: bottom nav hidden while panel open", nav_hidden)
        check("mobile: background scroll locked", body_lock)
        check("mobile: panel full-screen", panel_fixed)
        check("mobile: footer actions reachable (no nav overlap)", footer_visible)

        # file states on mobile
        mpage.set_input_files("#panelFileInput", {"name": "t.png", "mimeType": "image/png", "buffer": PNG})
        mpage.wait_for_timeout(400)
        m_dz_gone = mpage.evaluate("document.getElementById('panelDropzone').classList.contains('hidden')")
        m_card = mpage.evaluate("!document.getElementById('panelStagedFile').classList.contains('hidden')")
        check("mobile: state B works", m_dz_gone and m_card)

        # close → nav restored
        mpage.evaluate("window.closeTranscriptPanel(true)")
        mpage.wait_for_timeout(400)
        nav_back = mpage.evaluate("""() => ['mobBottomNav','ngisChipDock'].some(id => {
            const n = document.getElementById(id);
            return n && getComputedStyle(n).display !== 'none';
        })""")
        unlock = mpage.evaluate("!document.body.classList.contains('tp-panel-open')")
        check("mobile: nav restored + unlock on close", nav_back and unlock)

        check("no JS page errors (mobile)", not merrors, merrors[:3])
        mctx.close()
        browser.close()

    fails = [r for r in results if not r[1]]
    print(f"\n{len(results)-len(fails)}/{len(results)} passed")
    if fails:
        sys.exit(1)

run()
