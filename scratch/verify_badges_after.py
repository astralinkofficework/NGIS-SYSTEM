import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ART_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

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

ALLOWED_SEMANTIC_BGS = {
    "rgb(23, 107, 69)",    # #176B45 Green Success
    "rgb(198, 40, 40)",    # #C62828 Red Error
    "rgb(150, 112, 0)",    # #967000 Yellow Pending
}
NEUTRAL_BG = "rgb(241, 245, 249)"
WHITE_FG = "rgb(255, 255, 255)"

EVAL_BADGES = """() => {
  const candidates = Array.from(document.querySelectorAll(
    '.status-badge, .ngis-status-badge, .badge, .status-pill, .smx-badge, .si-badge, .exw-status[class*="is-"], .cms-status-pill, [id*="StatusBadge"]'
  ));
  const seen = new Set();
  const out = [];
  for (const el of candidates) {
    if (seen.has(el)) continue;
    seen.add(el);
    if (el.closest('button, a.btn, .sidebar, #sidebar, nav, .hero-topbar, #ngisGlobalNavbar, thead, .hero-chips')) continue;
    if (el.hasAttribute('data-neutral-badge')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const txt = (el.textContent || '').replace(/\\s+/g, ' ').trim();
    if (!txt || txt === '—') continue;
    out.push({
      cls: String(el.className || ''),
      semantic: el.getAttribute('data-semantic-variant') || '',
      text: txt,
      bg: cs.backgroundColor,
      fg: cs.color,
      br: cs.borderRadius,
      bw: cs.borderTopWidth,
      fw: parseInt(cs.fontWeight, 10) || 400,
      fs: cs.fontSize,
      h: Math.round(r.height * 10) / 10,
      isNeutral: el.classList.contains('status-neutral') || el.classList.contains('badge-neutral') || el.classList.contains('badge-gray') || el.classList.contains('si-badge-gray') || el.classList.contains('smx-badge') && el.classList.contains('neutral')
    });
  }
  return out;
}"""

def main():
    total_badges = 0
    failures = []
    console_errors = []
    shots = {
        "/pages/teacher/teacher-submissions.html": f"{ART_DIR}/after_badges_teacher_submissions.png",
        "/pages/teacher/teacher-reports.html": f"{ART_DIR}/after_badges_teacher_reports.png",
        "/pages/admin/admin-services.html": f"{ART_DIR}/after_badges_admin_services.png",
        "/pages/admin/admin-assignments.html": f"{ART_DIR}/after_badges_admin_assignments.png",
        "/pages/principal/principal-services.html": f"{ART_DIR}/after_badges_principal_services.png",
        "/pages/student/student-assignments.html": f"{ART_DIR}/after_badges_student_assignments.png",
    }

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
            page.on("console", lambda m: console_errors.append(f"{role}:{page.url}:{m.text}") if m.type == "error" else None)

            for path in paths:
                try:
                    page.goto(BASE + path, wait_until="networkidle", timeout=12000)
                except Exception:
                    page.goto(BASE + path, wait_until="domcontentloaded", timeout=12000)
                page.wait_for_timeout(450)
                badges = page.evaluate(EVAL_BADGES)
                total_badges += len(badges)
                page_bad = []
                for b in badges:
                    if b["isNeutral"]:
                        if b["br"] != "9999px" or b["bw"] != "0px":
                            page_bad.append(b)
                        continue
                    ok = (
                        b["bg"] in ALLOWED_SEMANTIC_BGS
                        and b["fg"] == WHITE_FG
                        and b["br"] == "9999px"
                        and b["bw"] == "0px"
                        and b["fw"] <= 500
                        and b["h"] >= 24.0
                    )
                    if not ok:
                        page_bad.append(b)
                if page_bad:
                    failures.append({"page": path, "bad": page_bad[:6]})
                status = "FAIL" if page_bad else "PASS"
                if badges or page_bad:
                    sample = [(b["text"], b["bg"], b["fg"], b["br"], b["bw"]) for b in badges[:3]]
                    print(f"[{status}] [{role:9}] {path:48} count={len(badges):2} bad={len(page_bad)} sample={sample}")
                if path in shots:
                    page.screenshot(path=shots[path], full_page=False)
            ctx.close()
        browser.close()

    print(f"\nSUMMARY: pages={len(PORTAL_PAGES)} total_badges={total_badges} bad_pages={len(failures)} console_errors={len(console_errors)}")
    if failures:
        print("FAILURES:", json.dumps(failures, indent=2))
    if console_errors:
        print("CONSOLE ERRORS:", console_errors[:10])

if __name__ == "__main__":
    main()
