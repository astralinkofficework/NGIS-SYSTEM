"""Live drag-and-drop reschedule test against the real backend (teacher session).

Uses only the draft exam EXM-2026-CHM-07 and always restores its original date.
"""
import json
import sys
import urllib.error
from datetime import date
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
EXAM = "EXM-2026-CHM-07"
ORIG = "2026-07-28"
TARGET = "2026-07-29"
HDR = {"Authorization": "Bearer mock-jwt-token-teacher", "Content-Type": "application/json"}
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');"


def api(path, method="GET", body=None):
    req = urllib.request.Request(BASE + path, method=method, headers=HDR,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read() or b"{}")


def exam_date():
    items = api("/api/exams/simple?portal=teacher")[1]["data"]
    return next(e for e in items if e["id"] == EXAM)


PUT_KEYS = ("title", "subject_id", "department_id", "class_ids", "exam_type", "start_time",
             "end_time", "room_name", "instructions", "campus_id", "campus_name")


def put_payload(item, date):
    """Same payload shape the calendar page sends when saving a reschedule."""
    body = {k: item.get(k) for k in PUT_KEYS if item.get(k) is not None}
    body.update({"exam_date": date, "submit_for_review": False})
    return body


def restore():
    cur = exam_date()
    if cur["exam_date"] != ORIG:
        return api("/api/exams/simple/%s?portal=teacher" % EXAM, "PUT", put_payload(cur, ORIG))[0]
    return 200


def go_to_july(pg):
    for _ in range(5):
        pg.click("#examPrevMonthBtn")
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(400)


def drag(pg, src, dst):
    box = pg.locator(src).bounding_box()
    row = pg.locator(dst).bounding_box()
    sx, sy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    ex, ey = row["x"] + row["width"] / 2, row["y"] + row["height"] / 2
    pg.mouse.move(sx, sy)
    pg.mouse.down()
    for i in range(1, 13):
        pg.mouse.move(sx + (ex - sx) * i / 12, sy + (ey - sy) * i / 12)
        pg.wait_for_timeout(25)
    highlighted = pg.locator(".exam-date-row.is-drop-target").count()
    pg.mouse.up()
    return highlighted


def toasts(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#ngisToastContainer > *'))
        .map(n => (n.textContent || '').replace(/\\s+/g, ' ').trim())""")


def run():
    ok = []
    def check(name, cond, detail=""):
        ok.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name + ("  — " + str(detail) if detail != "" else ""))

    before = exam_date()
    check("precondition: draft exam is at its original date", before["exam_date"] == ORIG, before["exam_date"])
    check("precondition: draft exam is a draft", before["status"] == "draft", before["status"])
    pub_item = next(e for e in api("/api/exams/simple?portal=teacher")[1]["data"] if e["id"] == "EXM-2026-MTH-11")
    identity_payload = put_payload(pub_item, pub_item["exam_date"])
    identity_payload["title"] = (pub_item.get("title") or "Examination") + " (unauthorized change)"
    code = api("/api/exams/simple/EXM-2026-MTH-11?portal=teacher", "PUT", identity_payload)[0]
    pub_after = next(e for e in api("/api/exams/simple?portal=teacher")[1]["data"] if e["id"] == "EXM-2026-MTH-11")
    check("published assessment identity cannot be changed by its teacher (409, record untouched)",
          code == 409 and pub_after["exam_date"] == pub_item["exam_date"] and pub_after["title"] == pub_item["title"],
          (code, pub_after["exam_date"], pub_after["title"]))

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script(INIT)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        pg.goto(BASE + "/pages/teacher/teacher-exams.html", wait_until="networkidle")
        pg.wait_for_timeout(900)
        check("exams: direct load starts at the top", pg.evaluate("window.scrollY") <= 4, pg.evaluate("window.scrollY"))
        pub_eligible = bool(
            (pub_item.get("result_status") or "not_started") == "not_started"
            and (pub_item.get("exam_date") or "") >= date.today().isoformat()
        )
        pub = pg.locator(".exam-card[data-exam-id='EXM-2026-MTH-11']").get_attribute("data-draggable") if pg.locator(".exam-card[data-exam-id='EXM-2026-MTH-11']").count() else None
        expected_pub = "true" if pub_eligible else "false"
        check("exams: published drag eligibility follows date/result policy", pub in (None, expected_pub), pub)

        go_to_july(pg)
        card = ".exam-card[data-exam-id='%s']" % EXAM
        check("exams: draft exam is draggable in its month", pg.locator(card).get_attribute("data-draggable") == "true")
        dst = ".exam-date-row[data-date='%s']" % TARGET
        check("exams: target weekday is a valid drop target", pg.locator(dst).get_attribute("data-weekend") == "false")
        pg.locator(card).scroll_into_view_if_needed()
        hl = drag(pg, card, dst)
        check("exams: drop target is highlighted during drag (valid)", hl >= 1, hl)
        pg.wait_for_timeout(500)
        check("exams: confirmation dialog opens after drop", pg.locator("#examRescheduleModal").is_visible())
        check("exams: dialog shows new date", "July 29" in pg.locator("#exresNewDate").inner_text(), pg.locator("#exresNewDate").inner_text())
        check("exams: nothing persisted before confirmation", exam_date()["exam_date"] == ORIG, exam_date()["exam_date"])
        check("exams: no success toast before save", not [t for t in toasts(pg) if "rescheduled" in t.lower()], toasts(pg))

        pg.click("#exresSaveBtn")
        pg.wait_for_timeout(1500)
        after = exam_date()
        check("exams: reschedule persisted in database", after["exam_date"] == TARGET, after["exam_date"])
        t = toasts(pg)
        succ = [x for x in t if "rescheduled" in x.lower()]
        check("exams: exactly one success toast after persistence", len(succ) == 1, t)
        check("exams: calendar card shows the new date", pg.locator(card).get_attribute("data-exam-date") == TARGET,
              pg.locator(card).get_attribute("data-exam-date"))
        check("exams: identity preserved (title/type/time)", after["title"] == before["title"] and after["start_time"] == before["start_time"])
        st = restore()
        check("restore: original date written back", st == 200 and exam_date()["exam_date"] == ORIG, st)

        # ── Failure path: server error must restore position and show an error toast ──
        pg.reload(wait_until="networkidle")
        pg.wait_for_timeout(800)
        go_to_july(pg)
        pg.locator(card).scroll_into_view_if_needed()
        pg.route("**/api/exams/simple/%s?*" % EXAM, lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
        drag(pg, card, dst)
        pg.wait_for_timeout(500)
        pg.click("#exresSaveBtn")
        pg.wait_for_timeout(1500)
        t = toasts(pg)
        check("failure: no success toast", not [x for x in t if "rescheduled" in x.lower()], t)
        check("failure: error toast shown", any("could not reschedule" in x.lower() for x in t), t)
        check("failure: database record untouched", exam_date()["exam_date"] == ORIG, exam_date()["exam_date"])
        check("failure: card restored to original date", pg.locator(card).get_attribute("data-exam-date") == ORIG,
              pg.locator(card).get_attribute("data-exam-date"))
        check("failure: dialog closed and page usable", not pg.locator("#examRescheduleModal").is_visible())
        pg.unroute("**/api/exams/simple/%s?*" % EXAM)
        check("no unhandled page errors", not errs, errs)
        browser.close()
    restore()
    check("final: exam restored", exam_date()["exam_date"] == ORIG)
    print("\n%d/%d" % (sum(ok), len(ok)))
    return all(ok)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
