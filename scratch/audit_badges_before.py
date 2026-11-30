import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

PORTAL_PAGES = [
    ("student", "/pages/student/student.html"),
    ("student", "/pages/student/student-assignments.html"),
    ("student", "/pages/student/student-services.html"),
    ("student", "/pages/student/student-lost-found.html"),
    ("student", "/pages/student/student-exams.html"),
    ("student", "/pages/student/student-profile.html"),
    ("teacher", "/pages/teacher/teacher.html"),
    ("teacher", "/pages/teacher/teacher-submissions.html"),
    ("teacher", "/pages/teacher/teacher-reports.html"),
    ("teacher", "/pages/teacher/teacher-roster.html"),
    ("teacher", "/pages/teacher/teacher-lessons.html"),
    ("teacher", "/pages/teacher/teacher-exams.html"),
    ("teacher", "/pages/teacher/teacher-services.html"),
    ("teacher", "/pages/teacher/teacher-lost-found.html"),
    ("admin", "/pages/admin/admin.html"),
    ("admin", "/pages/admin/admin-classes.html"),
    ("admin", "/pages/admin/admin-departments.html"),
    ("admin", "/pages/admin/admin-services.html"),
    ("admin", "/pages/admin/admin-student-profiles.html"),
    ("admin", "/pages/admin/admin-teacher-profiles.html"),
    ("admin", "/pages/admin/admin-timetables.html"),
    ("admin", "/pages/admin/admin-exams.html"),
    ("admin", "/pages/admin/admin-assignments.html"),
    ("admin", "/pages/admin/admin-lost-found.html"),
    ("admin", "/pages/admin/admin-dashboard-content.html"),
    ("admin", "/pages/admin/admin-system-school-year.html"),
    ("principal", "/pages/principal/principal.html"),
    ("principal", "/pages/principal/principal-services.html"),
    ("principal", "/pages/principal/principal-requests.html"),
    ("principal", "/pages/principal/principal-exams.html"),
    ("principal", "/pages/principal/principal-timetables.html"),
    ("principal", "/pages/principal/principal-student-profiles.html"),
    ("principal", "/pages/principal/principal-teacher-profiles.html"),
]

ROLE_USERS = {
    "student": {"id": "2026-STD-0144", "email": "student@ngis.edu.kh", "name": "Sokha Chan", "role": "student", "portal": "student", "campus": "Main Campus"},
    "teacher": {"id": "TCH-2024-042", "email": "sarah.jenkins@ngis.edu.kh", "name": "Dr. Sarah Jenkins", "role": "teacher", "portal": "teacher", "campus": "Main Campus"},
    "admin": {"id": "ADM-2024-001", "email": "admin@ngis.edu.kh", "name": "Heng Samnang", "role": "admin", "portal": "admin", "campus": "Main Campus"},
    "principal": {"id": "PRN-2024-001", "email": "principal@ngis.edu.kh", "name": "Dr. Vanna", "role": "principal", "portal": "principal", "campus": "Main Campus"},
}

EVAL_BADGES = """() => {
  const candidates = Array.from(document.querySelectorAll(
    '.badge, .ngis-badge, .status-badge, .status-pill, .ngis-status-badge, .ngis-status-indicator, .ngis-state-chip, .smx-badge, .si-badge, .exw-status, .cms-status-pill, .cms-pill, table span, [class*="status-badge"], [id*="StatusBadge"]'
  ));
  const seen = new Set();
  const out = [];
  const statusRegex = /^(active|graded|completed|approved|published|successful|verified|resolved|paid|missing|rejected|failed|overdue|cancelled|canceled|expired|unsuccessful|declined|denied|absent|restricted|suspended|pending|submitted|awaiting evaluation|pending approval|pending review|under review|in review|in progress|needs correction|needs revision|needs clarification|late|unpublished|draft|queued|open|waiting decision|cleared & released|approved & synced|submitted — awaiting review|late — awaiting evaluation|claim pending|on hold|not started|locked|unlocked)/i;
  for (const el of candidates) {
    if (seen.has(el)) continue;
    seen.add(el);
    if (el.closest('button, a.btn, .sidebar, nav, .hero-topbar, #ngisGlobalNavbar, thead')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const txt = (el.textContent || '').replace(/\\s+/g, ' ').trim();
    if (!txt || txt.length > 48) continue;
    const isExplicitBadge = el.matches('.badge, .ngis-badge, .status-badge, .status-pill, .ngis-status-badge, .ngis-status-indicator, .ngis-state-chip, .smx-badge, .si-badge, .exw-status, .cms-status-pill, .cms-pill, [id*="StatusBadge"]');
    if (!isExplicitBadge && !statusRegex.test(txt)) continue;
    out.push({
      tag: el.tagName,
      cls: String(el.className || '').slice(0, 90),
      text: txt,
      bg: cs.backgroundColor,
      fg: cs.color,
      br: cs.borderRadius,
      bw: cs.borderTopWidth,
      fw: cs.fontWeight,
      fs: cs.fontSize,
      h: Math.round(r.height * 10) / 10,
    });
  }
  return out;
}"""

def main():
    report = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        by_role = {}
        for role, path in PORTAL_PAGES:
            by_role.setdefault(role, []).append(path)
        for role, paths in by_role.items():
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            user_json = json.dumps(ROLE_USERS[role])
            ctx.add_init_script(f"localStorage.setItem('ngis-auth-session', JSON.stringify({{token:'dev-token', user:{user_json}}})); localStorage.setItem('ngis-theme','light');")
            page = ctx.new_page()
            for path in paths:
                try:
                    page.goto(BASE + path, wait_until="networkidle", timeout=12000)
                except Exception:
                    page.goto(BASE + path, wait_until="domcontentloaded", timeout=12000)
                page.wait_for_timeout(450)
                badges = page.evaluate(EVAL_BADGES)
                report.append({"role": role, "page": path, "count": len(badges), "badges": badges[:12]})
                sample = [(b["text"], b["bg"], b["fg"], b["br"], b["bw"]) for b in badges[:4]]
                print(f"[{role:9}] {path:48} count={len(badges):2} sample={sample}")
            ctx.close()
        browser.close()
    with open("scratch/badges_before.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

if __name__ == "__main__":
    main()
