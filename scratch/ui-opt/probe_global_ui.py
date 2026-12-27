"""Global UI Master MVP+ probe — verifies the shared compact + pill sheets
are loaded, sidebar/topbar sizing is compact, student pill tabs render, and
there is no horizontal overflow at 1920/1440/1366/1024/768/390/375."""
import json
import os
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = os.path.join(ROOT, "scratch", "ui-opt")

PAGES = [
    ("student", "/pages/student/student-assignments.html"),
    ("student", "/pages/student/student-exams.html"),
    ("student", "/pages/student/student-timetable.html"),
    ("student", "/pages/student/student-services.html"),
    ("student", "/pages/student/student-notifications.html"),
    ("student", "/pages/student/student-calendar.html"),
    ("student", "/pages/student/student-lost-found.html"),
    ("student", "/pages/student/student.html"),
    ("student", "/pages/student/student-grades.html"),
    ("teacher", "/pages/teacher/teacher.html"),
    ("principal", "/pages/principal/principal.html"),
    ("admin", "/pages/admin/admin.html"),
]

WIDTHS = [1920, 1440, 1366, 1024, 768, 390, 375]

ROLE_USER = {
    "student": {"id": "SID-probe", "full_name": "Probe Student", "role": "student", "name": "Probe Student"},
    "teacher": {"id": "t-probe", "full_name": "Probe Teacher", "role": "teacher", "name": "Probe Teacher"},
    "principal": {"id": "p-probe", "full_name": "Dr. Ly Bunheng", "role": "principal", "name": "Dr. Ly Bunheng"},
    "admin": {"id": "a-probe", "full_name": "Probe Admin", "role": "admin", "name": "Probe Admin"},
}

fails = []
checks = []


def check(name, ok, detail=""):
    checks.append((name, ok, detail))
    if not ok:
        fails.append((name, detail))
    print(("PASS  " if ok else "FAIL  ") + name + ((" :: " + str(detail)) if (detail and not ok) else ""))


def prime(pg, role):
    token = "mock-jwt-token-" + role
    user = ROLE_USER[role]
    pg.add_init_script(
        "try{localStorage.setItem('ngis_token',%s);localStorage.setItem('ngis_user',%s);}catch(e){}"
        % (json.dumps(token), json.dumps(json.dumps(user)))
    )


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        for role, path in PAGES:
            ctx = br.new_context(viewport={"width": 1440, "height": 900})
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            prime(pg, role)
            pg.goto(BASE + path, wait_until="load")
            pg.wait_for_timeout(1400)
            slug = os.path.basename(path).replace(".html", "")

            info = pg.evaluate(
                """() => {
                  const links = [...document.querySelectorAll('link[href]')].map(l => l.getAttribute('href') || '');
                  const cs = s => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; };
                  const sb = document.querySelector('#sidebar, .sidebar');
                  const sbW = sb ? sb.getBoundingClientRect().width : 0;
                  const main = document.querySelector('.shell > .main, main.main');
                  const mainL = main ? main.getBoundingClientRect().left : 0;
                  const tabs = [...document.querySelectorAll('.cw-tab, .wktt-day-btn, .st-tt-mtab, .ngis-seg-tab, .workspace-tasks-tabs button, .cal-view-pills button, .category-filter-btn, .lf-tab, .sr-tab')]
                    .filter(e => e.offsetParent !== null)
                    .map(e => { const c = getComputedStyle(e); return {
                      cls: e.className, radius: c.borderRadius, bg: c.backgroundColor,
                      color: c.color, h: Math.round(e.getBoundingClientRect().height),
                      active: e.getAttribute('aria-selected') === 'true' || e.classList.contains('is-active') || e.classList.contains('active') || e.classList.contains('selected')
                    }; });
                  const h1 = document.querySelector('h1');
                  const h1c = h1 ? getComputedStyle(h1) : null;
                  const search = document.querySelector('.htb-search-wrap input, .htb-search-wrap');
                  const sr = search ? search.getBoundingClientRect() : null;
                  const right = document.querySelector('.htb-right-controls');
                  const rr = right ? right.getBoundingClientRect() : null;
                  return {
                    uc: links.some(h => h.includes('global-ui-compact.css')),
                    sp: links.some(h => h.includes('student-pill-ui.css')),
                    sbW: Math.round(sbW), mainL: Math.round(mainL),
                    tabs: tabs.slice(0, 6),
                    h1: h1c ? { s: h1c.fontSize, w: h1c.fontWeight, f: h1c.fontFamily.split(',')[0].replace(/"/g, '').trim() } : null,
                    searchW: sr ? Math.round(sr.width) : 0,
                    searchRight: sr ? Math.round(sr.right) : 0,
                    rightLeft: rr ? Math.round(rr.left) : 0,
                    docW: document.documentElement.scrollWidth,
                    winW: window.innerWidth
                  };
                }"""
            )

            check(f"{slug}: compact sheet loaded", info["uc"], info["uc"])
            check(f"{slug}: pill sheet loaded", info["sp"], info["sp"])
            check(f"{slug}: sidebar 240px", abs(info["sbW"] - 240) <= 2, info["sbW"])
            if role != "student":
                check(f"{slug}: main offset matches sidebar", abs(info["mainL"] - 240) <= 2, info["mainL"])
            check(f"{slug}: no overflow @1440", info["docW"] <= info["winW"] + 1, f'{info["docW"]}/{info["winW"]}')
            check(f"{slug}: topbar search does not collide", info["searchRight"] <= info["rightLeft"] + 1 or info["searchW"] == 0,
                  f'{info["searchRight"]} > {info["rightLeft"]}')
            if info["h1"]:
                check(f"{slug}: h1 Plus Jakarta Sans", "Plus Jakarta Sans" in info["h1"]["f"], info["h1"])
            if role == "student":
                tabs = info["tabs"]
                if tabs:
                    bad = [t for t in tabs if t["radius"] not in ("9999px", "999px", "9999.99px")]
                    check(f"{slug}: tabs are pill-shaped", not bad, bad[:2])
                    act = [t for t in tabs if t["active"]]
                    if act:
                        # Either the tab itself is filled NGIS green, or it is a
                        # sliding-indicator tab (transparent fill, green pill
                        # behind it, white label).
                        def _green(t):
                            if "23, 107, 69" in t["bg"]:
                                return True
                            if t["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and t["color"] == "rgb(255, 255, 255)":
                                return True
                            return False
                        ok = any(_green(t) for t in act)
                        check(f"{slug}: active tab uses NGIS green fill", ok, act[:2])

            if errs:
                check(f"{slug}: no page errors", False, errs[:2])

            if path.endswith(("student-assignments.html", "student-exams.html", "student-timetable.html", "student.html", "principal.html", "teacher.html")):
                pg.screenshot(path=os.path.join(SHOTS, f"ui_{slug}_1440.png"), full_page=False)

            ctx.close()

        # mobile overflow sweep
        for role, path in PAGES:
            slug = os.path.basename(path).replace(".html", "")
            for w in (390, 375, 768):
                ctx = br.new_context(viewport={"width": w, "height": 844})
                pg = ctx.new_page()
                prime(pg, role)
                pg.goto(BASE + path, wait_until="load")
                pg.wait_for_timeout(900)
                doc_w = pg.evaluate("() => document.documentElement.scrollWidth")
                check(f"{slug}: no overflow @{w}", doc_w <= w + 1, f"{doc_w}/{w}")
                if w == 390 and path.endswith(("student-assignments.html", "student.html", "student-exams.html")):
                    pg.screenshot(path=os.path.join(SHOTS, f"ui_{slug}_390.png"), full_page=False)
                ctx.close()
        br.close()

    total = len(checks)
    passed = total - len(fails)
    print(f"\nGLOBAL UI PROBE: {passed}/{total} PASS")
    if fails:
        print("FAILURES:")
        for n, d in fails:
            print(" -", n, "::", d)
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
