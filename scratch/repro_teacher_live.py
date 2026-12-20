"""Live reproduction pass for the Teacher Portal (real server, real teacher token).

Evidence collector only: it does not modify any record. Reports, per page and width,
console errors, failed API calls, horizontal overflow, plus issue-specific checks.
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/"
TOKEN = "mock-jwt-token-teacher"
PAGES = [
    "teacher.html", "teacher-roster.html", "teacher-student-profile.html",
    "teacher-submissions.html", "teacher-reports.html", "teacher-lessons.html",
    "teacher-exams.html", "teacher-calendar.html", "teacher-lost-found.html",
    "teacher-announcements.html", "teacher-incident-reports.html",
    "teacher-notifications.html", "teacher-profile.html", "teacher-departments.html",
    "teacher-documents.html", "teacher-gradebook.html", "teacher-timetable.html",
]
INIT = """
localStorage.setItem('ngis_token', %s);
localStorage.setItem('ngis_demo_mode', '0');
localStorage.removeItem('ngis:roster:state');
""" % json.dumps(TOKEN)


def run():
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in ((1440, 900), (390, 844)):
            for name in PAGES:
                ctx = browser.new_context(viewport={"width": width, "height": height})
                ctx.add_init_script(INIT)
                pg = ctx.new_page()
                errs, fails = [], []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:200]))
                pg.on("console", lambda m, errs=errs: errs.append("console.error: " + m.text[:200])
                      if m.type == "error" and "tailwind" not in m.text.lower() else None)
                pg.on("response", lambda r, fails=fails: fails.append("%s %s" % (r.status, r.url.split("3000")[-1][:90]))
                      if r.status >= 400 and "/api/" in r.url else None)
                try:
                    pg.goto(BASE + name, wait_until="networkidle", timeout=20000)
                except Exception as exc:
                    fails.append("goto: " + str(exc)[:100])
                pg.wait_for_timeout(1200)
                info = pg.evaluate("""() => ({
                    scrollY: window.scrollY,
                    sw: document.documentElement.scrollWidth,
                    cw: document.documentElement.clientWidth,
                    h1: (document.querySelector('h1') || {}).textContent || '',
                    body: (document.body.innerText || '').slice(0, 400000)
                })""")
                key = "%s@%d" % (name, width)
                out[key] = {
                    "scrollY": info["scrollY"], "overflow": info["sw"] - info["cw"],
                    "h1": info["h1"].strip()[:60], "errors": errs[:6], "failed_api": fails[:8],
                }
                b = info["body"]
                low = b.lower()
                if name == "teacher-exams.html":
                    out[key]["draggable"] = pg.locator("[data-draggable='true']").count()
                if name == "teacher-reports.html":
                    out[key]["replace_file_text"] = "Replace File" in b
                    out[key]["rows"] = pg.locator("table tbody tr").count()
                if name == "teacher-calendar.html":
                    out[key]["now_indicator"] = pg.evaluate("""() => document.querySelectorAll(
                        '[class*=\"now\"],[class*=\"current-time\"],[data-now-indicator]').length""")
                if name == "teacher-submissions.html":
                    out[key]["tabs"] = pg.evaluate("""() => Array.from(document.querySelectorAll('[role=tab],.ngis-segmented button'))
                        .map(b => ({t: (b.textContent||'').trim().slice(0,30), sel: b.getAttribute('aria-selected'),
                                    cls: b.className, color: getComputedStyle(b).color}))""")
                if name == "teacher-profile.html":
                    out[key]["edit_profile"] = "Edit Profile" in b
                    out[key]["change_photo"] = "Change Photo" in b
                if name == "teacher-notifications.html":
                    out[key]["desc"] = "Student coursework submissions, administrative notices, and department communications" in b
                if name == "teacher.html":
                    out[key]["faculty_card"] = ("Faculty ID Card" in b) or ("id-card" in (pg.content() or ""))
                if name == "teacher-roster.html":
                    out[key]["rows"] = pg.locator("#rosterTableBody tr[data-student-id]").count()
                    out[key]["count"] = pg.locator("#feedbackCount").inner_text() if pg.locator("#feedbackCount").count() else None
                if "undefined" in low or "null" in low or "nan" in low.replace("nang", ""):
                    out[key]["bad_tokens"] = [t for t in ("undefined", "null", "NaN") if t.lower() in low]
                ctx.close()
        browser.close()
    return out


if __name__ == "__main__":
    data = run()
    for k, v in data.items():
        flags = []
        if v["scrollY"] > 4:
            flags.append("SCROLLY=%d" % v["scrollY"])
        if v["overflow"] > 1:
            flags.append("OVERFLOW=%d" % v["overflow"])
        if v["errors"]:
            flags.append("ERR=%s" % v["errors"])
        if v["failed_api"]:
            flags.append("APIFAIL=%s" % v["failed_api"])
        for extra in ("draggable", "replace_file_text", "rows", "now_indicator", "tabs", "edit_profile",
                      "change_photo", "desc", "faculty_card", "count", "bad_tokens"):
            if extra in v:
                flags.append("%s=%s" % (extra, v[extra]))
        print("== %s | h1=%r" % (k, v["h1"]))
        for f in flags:
            print("     " + f)
