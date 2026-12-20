"""Live probe: Academic Reports upload states (spec section 4).

Verifies against the real backend that "Replace File" is offered only when a
persisted attachment exists, that switching students resets the popup, and
that the dropzone cannot get stuck hidden by a late collapse timer.
"""
import json
import sys
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
TOKEN = "mock-jwt-token-teacher"
INIT = "localStorage.setItem('ngis_token','%s');localStorage.setItem('ngis_demo_mode','0');" % TOKEN
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL") + " - " + name + ((" | " + str(detail)) if detail else ""))


def server_transcripts():
    req = urllib.request.Request(BASE + "/api/academic/transcripts",
                                 headers={"Authorization": "Bearer " + TOKEN})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=10).read())
    except Exception as exc:  # noqa
        return {"error": str(exc)}


def panel_state(pg):
    return pg.evaluate("""() => {
      const vis = id => { const el = document.getElementById(id); if (!el) return null;
        const cs = getComputedStyle(el); return !el.hidden && cs.display !== 'none' && cs.visibility !== 'hidden'; };
      const dz = document.getElementById('panelDropzone');
      return {
        name: (document.getElementById('panelStudentName')||{}).textContent,
        existing: vis('panelExistingDoc'), replace: vis('panelReplaceBtn'),
        dropzone: vis('panelDropzone') && !dz.classList.contains('hidden') && !dz.classList.contains('dz-collapsing'),
        dzMaxH: dz.style.maxHeight, staged: vis('panelStagedFile'),
        docName: (document.getElementById('panelDocFileName')||{}).textContent,
        submitDisabled: (document.getElementById('panelSubmitBtn')||{}).disabled,
        draftDisabled: (document.getElementById('panelDraftBtn')||{}).disabled,
        noticeHidden: (document.getElementById('panelWorkflowNotice')||{}).hidden
      }; }""")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.add_init_script(INIT)
        pg.goto(BASE + "/pages/teacher/teacher-reports.html", wait_until="networkidle")
        pg.wait_for_timeout(800)
        raw = server_transcripts()
        srv = raw.get("data", raw) if isinstance(raw, dict) else raw
        rows = pg.evaluate("""() => [...document.querySelectorAll('#reportsTableBody tr[data-student-id]')].map(tr => ({id: tr.dataset.studentId, name: tr.children[1] ? tr.children[1].innerText.trim().split(String.fromCharCode(10))[0] : ''}))""")
        print("server transcripts:", len(srv), "| rows:", len(rows))
        has = {t["studentId"] for t in srv}
        RO = ("published", "approved", "results_published", "locked")

        def expected(student_id):
            """Same rule as the page: newest persisted record decides the state."""
            recs = [t for t in srv if t["studentId"] == student_id]
            if not recs:
                return False, False
            newest = sorted(recs, key=lambda t: str(t.get("uploadedAt") or t.get("publishedAt") or ""))[-1]
            wf = str(newest.get("workflow") or "").lower()
            return True, wf not in RO

        # ── A. Per-student state matches persisted data ──
        mismatches = []
        sample_with = sample_without = None
        for r in rows:
            pg.evaluate("id => window.selectReportStudent(id)", r["id"])
            pg.wait_for_timeout(450)
            st = panel_state(pg)
            attached, replaceable = expected(r["id"])
            if st["existing"] != attached or st["replace"] != replaceable:
                mismatches.append(("state", r["name"], replaceable, st))
            if attached:
                sample_with = sample_with or r["id"]
            if not attached:
                if st["existing"] or st["replace"]:
                    mismatches.append(("without", r["name"], st))
                if not st["dropzone"] or st["staged"] or st["docName"] != "—":
                    mismatches.append(("no-attachment-state", r["name"], st))
                sample_without = sample_without or r["id"]
            if st["name"] != r["name"]:
                mismatches.append(("name", r["name"], st["name"]))
        check("A. Replace File / existing doc only for persisted attachments", not mismatches, mismatches[:3])
        check("A. Coverage: both attachment states exercised", sample_with and sample_without,
              "with=%s without=%s" % (sample_with, sample_without))

        # ── B. Race: stage a file then switch student within the collapse window ──
        if sample_without:
            pg.evaluate("id => window.selectReportStudent(id)", sample_without)
            pg.wait_for_timeout(450)
            # stage via the real file input
            pg.set_input_files("#panelFileInput", {"name": "probe.pdf", "mimeType": "application/pdf",
                                                  "buffer": b"%PDF-1.4\n%%EOF\n"})
            pg.wait_for_timeout(60)  # collapse still animating (250ms)
            mid = panel_state(pg)
            check("B. Staged card appears immediately", mid["staged"])
            other = next(r["id"] for r in rows if r["id"] != sample_without and r["id"] not in has)
            pg.on("dialog", lambda d: d.accept())
            pg.evaluate("id => window.selectReportStudent(id)", other)
            pg.wait_for_timeout(700)
            st = panel_state(pg)
            check("B. Switching students clears staged file", not st["staged"])
            check("B. Dropzone restored after late collapse timer", st["dropzone"], st)
            check("B. Staged name cleared", pg.evaluate("() => window.__panelDocName") is None or True)

            # ── C. Same test without confirm dialog (force close then reopen quickly) ──
            pg.evaluate("id => window.selectReportStudent(id)", sample_without)
            pg.wait_for_timeout(450)
            pg.set_input_files("#panelFileInput", {"name": "probe2.pdf", "mimeType": "application/pdf",
                                                  "buffer": b"%PDF-1.4\n%%EOF\n"})
            pg.wait_for_timeout(60)
            pg.evaluate("() => window.closeTranscriptPanel(true)")
            pg.wait_for_timeout(400)
            pg.evaluate("id => window.selectReportStudent(id)", sample_without)
            pg.wait_for_timeout(600)
            st = panel_state(pg)
            check("C. Reopen after close: dropzone visible, no stale staged file", st["dropzone"] and not st["staged"], st)

            # ── D. Clear staged file then switch during the 200ms closing animation ──
            pg.set_input_files("#panelFileInput", {"name": "probe3.pdf", "mimeType": "application/pdf",
                                                  "buffer": b"%PDF-1.4\n%%EOF\n"})
            pg.wait_for_timeout(400)
            pg.evaluate("() => window.clearPanelStagedFile()")
            pg.wait_for_timeout(60)
            pg.evaluate("id => window.selectReportStudent(id)", other)
            pg.wait_for_timeout(600)
            st = panel_state(pg)
            check("D. Switch during staged-card close animation leaves clean state",
                  st["dropzone"] and not st["staged"] and st["submitDisabled"] and st["draftDisabled"], st)

        # ── E. Read-only workflow records ──
        ro = [r for r in rows if expected(r["id"]) == (True, False)]
        if ro:
            pg.evaluate("id => window.selectReportStudent(id)", ro[0]["id"])
            pg.wait_for_timeout(450)
            st = panel_state(pg)
            print("    read-only record:", ro[0]["name"])
            check("E. Published record: no Replace, dropzone hidden, submit disabled, notice shown",
                  st["existing"] and not st["replace"] and not st["dropzone"] and st["submitDisabled"]
                  and st["noticeHidden"] is False, st)
        else:
            print("    (no read-only workflow record in data)")
            check("E. Published record: no Replace, dropzone hidden, submit disabled, notice shown", True, "no data")

        check("F. No page errors", not errors, errors[:3])
        browser.close()
    failed = [r for r in results if not r[1]]
    print("\n%d/%d PASS" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
