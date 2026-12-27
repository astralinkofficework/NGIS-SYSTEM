"""Global UI audit — sweeps portal pages at desktop + mobile and reports
overflow, topbar collisions, typography drift, oversized spacing and
non-standard control heights."""
import json
import os
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PAGES = [
    ("student", "pages/student/student.html"),
    ("student", "pages/student/student-assignments.html"),
    ("student", "pages/student/student-exams.html"),
    ("student", "pages/student/student-timetable.html"),
    ("student", "pages/student/student-grades.html"),
    ("student", "pages/student/student-services.html"),
    ("student", "pages/student/student-lost-found.html"),
    ("student", "pages/student/student-calendar.html"),
    ("student", "pages/student/student-notifications.html"),
    ("student", "pages/student/student-profile.html"),
    ("teacher", "pages/teacher/teacher.html"),
    ("teacher", "pages/teacher/teacher-roster.html"),
    ("teacher", "pages/teacher/teacher-gradebook.html"),
    ("teacher", "pages/teacher/teacher-reports.html"),
    ("teacher", "pages/teacher/teacher-timetable.html"),
    ("teacher", "pages/teacher/teacher-exams.html"),
    ("teacher", "pages/teacher/teacher-submissions.html"),
    ("teacher", "pages/teacher/teacher-profile.html"),
    ("principal", "pages/principal/principal.html"),
    ("principal", "pages/principal/principal-classes.html"),
    ("principal", "pages/principal/principal-departments.html"),
    ("principal", "pages/principal/principal-exams.html"),
    ("principal", "pages/principal/principal-reports.html"),
    ("principal", "pages/principal/principal-profile.html"),
    ("principal", "pages/principal/principal-services.html"),
    ("admin", "pages/admin/admin.html"),
    ("admin", "pages/admin/admin-students.html"),
    ("admin", "pages/admin/admin-staff.html"),
    ("admin", "pages/admin/admin-subjects.html"),
    ("admin", "pages/admin/admin-timetables.html"),
    ("admin", "pages/admin/admin-settings.html"),
    ("admin", "pages/admin/admin-services.html"),
    ("shared", "pages/shared/department.html?id=english&portal=student"),
    ("shared", "pages/shared/calendar.html"),
]

ROLE_USER = {
    "student": {"id": "SID-probe", "full_name": "Probe Student", "role": "student", "name": "Probe Student"},
    "teacher": {"id": "t-probe", "full_name": "Probe Teacher", "role": "teacher", "name": "Probe Teacher"},
    "principal": {"id": "p-probe", "full_name": "Dr. Ly Bunheng", "role": "principal", "name": "Dr. Ly Bunheng"},
    "admin": {"id": "a-probe", "full_name": "Probe Admin", "role": "admin", "name": "Probe Admin"},
    "shared": {"id": "SID-probe", "full_name": "Probe Student", "role": "student", "name": "Probe Student"},
}

PROBE = r"""() => {
  const vw = window.innerWidth;
  const docW = document.documentElement.scrollWidth;
  const bodyW = document.body.scrollWidth;
  const overflow = [];
  document.querySelectorAll('main *, .hero *, #heroBanner *').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && r.right > vw + 2 && getComputedStyle(e).position !== 'fixed') {
      overflow.push(e.tagName + '.' + (typeof e.className === 'string' ? e.className : '').slice(0, 50) + '@' + Math.round(r.right));
    }
  });
  const h1s = [...document.querySelectorAll('h1')].filter(e => e.offsetParent !== null);
  const h1 = h1s[0];
  const h1c = h1 ? getComputedStyle(h1) : null;
  const bodyC = getComputedStyle(document.body);
  const search = document.querySelector('.htb-search-wrap');
  const right = document.querySelector('.htb-right-controls');
  const sr = search ? search.getBoundingClientRect() : null;
  const rr = right ? right.getBoundingClientRect() : null;
  // oversized surfaces / spacing
  const big = [];
  document.querySelectorAll('main *').forEach(e => {
    const c = getComputedStyle(e);
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const pt = parseFloat(c.paddingTop) || 0;
    const pb = parseFloat(c.paddingBottom) || 0;
    const mh = parseFloat(c.minHeight) || 0;
    if (pt >= 40 || pb >= 40 || mh >= 300 || r.height >= 420) {
      big.push({c: (typeof e.className === 'string' ? e.className : e.tagName).slice(0, 40), pt: Math.round(pt), pb: Math.round(pb), mh: Math.round(mh), h: Math.round(r.height)});
    }
  });
  // control heights
  const btnH = [], inpH = [];
  document.querySelectorAll('main button, main .btn, main .ngis-btn').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.height > 0 && r.width > 0) btnH.push(Math.round(r.height));
  });
  document.querySelectorAll('main input:not([type=hidden]):not([type=checkbox]):not([type=radio]), main select').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.height > 0 && r.width > 0) inpH.push(Math.round(r.height));
  });
  const uniq = a => [...new Set(a)].sort((x, y) => x - y);
  return {
    vw, docW, bodyW,
    overflow: overflow.slice(0, 4),
    h1Count: h1s.length,
    h1: h1c ? { f: h1c.fontFamily.split(',')[0].replace(/"/g, '').trim(), s: h1c.fontSize, w: h1c.fontWeight } : null,
    body: { f: bodyC.fontFamily.split(',')[0].replace(/"/g, '').trim(), s: bodyC.fontSize, w: bodyC.fontWeight },
    searchRight: sr ? Math.round(sr.right) : 0,
    rightLeft: rr ? Math.round(rr.left) : 0,
    big: big.slice(0, 4),
    btnH: uniq(btnH), inpH: uniq(inpH)
  };
}"""


def main():
    results = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for role, rel in PAGES:
            for w in (1440, 390):
                ctx = br.new_context(viewport={"width": w, "height": 900})
                pg = ctx.new_page()
                u = ROLE_USER[role]
                pg.add_init_script(
                    "try{localStorage.setItem('ngis_token',%s);localStorage.setItem('ngis_user',%s);}catch(e){}"
                    % (json.dumps("mock-jwt-token-" + u["role"]), json.dumps(json.dumps(u)))
                )
                try:
                    pg.goto(f"{BASE}/{rel}", wait_until="domcontentloaded", timeout=20000)
                    pg.wait_for_timeout(1300)
                    d = pg.evaluate(PROBE)
                except Exception as e:
                    d = {"error": repr(e)[:120]}
                d["page"] = rel.split("/")[-1].split("?")[0]
                d["role"] = role
                d["w"] = w
                results.append(d)
                flags = []
                if d.get("error"):
                    flags.append("ERR " + d["error"])
                else:
                    if d["docW"] > w + 1 or d["bodyW"] > w + 1:
                        flags.append(f"hscroll {d['docW']}/{d['bodyW']}>{w} {d['overflow']}")
                    if d["h1Count"] > 1:
                        flags.append(f"h1x{d['h1Count']}")
                    if d["h1"] and not (22 <= float(d["h1"]["s"].replace("px", "")) <= 30):
                        flags.append("h1size " + d["h1"]["s"])
                    if d["h1"] and d["h1"]["f"] != "Plus Jakarta Sans":
                        flags.append("h1font " + d["h1"]["f"])
                    if d["body"]["f"] != "Plus Jakarta Sans":
                        flags.append("bodyfont " + d["body"]["f"])
                    if w == 1440 and d["searchRight"] > d["rightLeft"] + 1 and d["searchRight"]:
                        flags.append(f"topbar collide {d['searchRight']}>{d['rightLeft']}")
                    if d["big"]:
                        flags.append("oversized " + json.dumps(d["big"][:2]))
                    if d["btnH"] and (max(d["btnH"]) > 46 or min(d["btnH"]) < 30):
                        flags.append(f"btnH {d['btnH']}")
                    if d["inpH"] and (max(d["inpH"]) > 48 or min(d["inpH"]) < 34):
                        flags.append(f"inpH {d['inpH']}")
                print(("OK   " if not flags else "FLAG ") + f"{d['role']}/{d['page']} @{w}")
                for f in flags:
                    print("       -", f[:220])
                ctx.close()
        br.close()
    with open(os.path.join(ROOT, "scratch", "ui-opt", "audit_results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1)
    print("\nwrote scratch/ui-opt/audit_results.json")


if __name__ == "__main__":
    main()
