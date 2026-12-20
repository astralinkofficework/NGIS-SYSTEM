"""Replay every GET API request the Teacher Portal makes as anonymous and as a student."""
import json
import re
import urllib.error
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
PAGES = ["teacher.html", "teacher-roster.html", "teacher-submissions.html", "teacher-reports.html",
         "teacher-lessons.html", "teacher-exams.html", "teacher-calendar.html", "teacher-lost-found.html",
         "teacher-announcements.html", "teacher-incident-reports.html", "teacher-notifications.html",
         "teacher-profile.html", "teacher-departments.html", "teacher-documents.html", "teacher-gradebook.html"]
INIT = "localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');"
STUDENT = {"Authorization": "Bearer mock-jwt-token-student"}
PRINCIPAL = {"Authorization": "Bearer mock-jwt-token-principal"}
SKIP = re.compile(r"/api/(nav/published|roles-mgmt/|security/|offline)")


def call(url, headers):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception as exc:
        return 0, str(exc).encode()


def personal(body):
    try:
        d = json.loads(body)
    except Exception:
        return False
    txt = json.dumps(d)
    return bool(re.search(r'"(firstName|lastName|dateOfBirth|dob|parentName|guardian|phone|email|address)"', txt, re.I)) and len(txt) > 60


def run():
    seen = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 1440, "height": 900})
        c.add_init_script(INIT)
        pg = c.new_page()
        pg.on("response", lambda r: seen.setdefault(r.url.split("3000", 1)[-1], r.status)
              if "/api/" in r.url and r.request.method == "GET" else None)
        for name in PAGES:
            try:
                pg.goto(BASE + "/pages/teacher/" + name, wait_until="networkidle", timeout=20000)
            except Exception:
                pass
            pg.wait_for_timeout(700)
        b.close()

    leaks = []
    print("unique GET endpoints observed: %d" % len(seen))
    for url, as_teacher in sorted(seen.items()):
        if SKIP.search(url):
            continue
        full = BASE + url
        anon, anon_body = call(full, {})
        stu, stu_body = call(full, STUDENT)
        flag = []
        if anon == 200 and personal(anon_body):
            flag.append("ANON-200-PERSONAL")
        elif anon == 200:
            flag.append("anon-200")
        if stu == 200 and personal(stu_body):
            flag.append("STUDENT-200-PERSONAL")
        elif stu == 200:
            flag.append("student-200")
        if flag:
            leaks.append((url, as_teacher, anon, stu, flag))
            print("  teacher=%s anon=%s student=%s  %s  %s" % (as_teacher, anon, stu, ",".join(flag), url[:95]))
    print("\nflagged: %d" % len(leaks))
    return leaks


if __name__ == "__main__":
    run()
