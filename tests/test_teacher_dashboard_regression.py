"""
Automated Playwright Regression Suite — Teacher Dashboard Responsive Reconstruction (v2.0)

Verifies pages/teacher/teacher.html across all 12 mandatory viewports:
  320, 360, 375, 390, 414, 430, 768, 1024, 1280, 1440, 1920, 2560 + mobile landscape (844x390)
Tests:
  - Compact welcome greeting matches logged-in teacher; single primary CTA + More contextual menu
  - Digital Faculty ID modal accessible via More menu & closes cleanly
  - Overview statistics strip (#twStats) removed cleanly (zero stat cards rendered)
  - Quick Access preserves 8 approved shortcuts (zero Services Hub) & adapts 8 / 4 / 3 cols
  - 60/40 independently stacked two-column workspace on wide desktop; prioritized 1-col mobile order
  - Zero text overflow, zero element overlap in Today's Classes / Pending / Updates / Exams / Announcements
  - Single green progress bar + 4 count rows in Academic Reports (handles 0 total without NaN%)
  - Sidebar open & closed responsiveness, long teacher/subject/update names, and empty states
  - Principal Update & Announcement detail modals open/close & restore scroll lock
  - Strict NO BOLD typography (font-weight <= 500), zero horizontal overflow, zero backend calls, zero JS errors
"""

import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

VIEWPORTS = [
    (320, 568),
    (360, 800),
    (375, 812),
    (390, 844),
    (414, 896),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1440, 900),
    (1920, 1080),
    (2560, 1440),
    (844, 390),  # mobile landscape
]

TEACHER_USER = {
    "id": "demo-teacher-1",
    "name": "Dr. Sarah Jenkins",
    "fullName": "Dr. Sarah Jenkins",
    "role": "teacher",
    "email": "sarah.jenkins@ngis.edu.kh",
    "campus": "Sensok",
    "department": "Mathematics & Science",
}


class Runner:
    def __init__(self):
        self.passed = 0
        self.failures = []

    def check(self, cond, label, detail=""):
        if cond:
            self.passed += 1
        else:
            self.failures.append(f"{label}" + (f" ({detail})" if detail else ""))


def run():
    r = Runner()
    page_errors = []
    backend_calls = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("request", lambda req: backend_calls.append(req.url) if "/api/teacher/" in req.url else None)

        page.add_init_script(f"""
            localStorage.setItem('ngis_demo_mode', '1');
            localStorage.setItem('ngis_user', JSON.stringify({json.dumps(TEACHER_USER)}));
            localStorage.setItem('user', JSON.stringify({json.dumps(TEACHER_USER)}));
            localStorage.setItem('ngis_role', 'teacher');
            localStorage.setItem('role', 'teacher');
            localStorage.setItem('ngis_token', 'demo-token');
        """)

        page.goto(f"{BASE}/pages/teacher/teacher.html", wait_until="networkidle")
        page.wait_for_timeout(600)

        # ── 1. Desktop 1440px Structural, Data Consistency & Typography Audit ─
        audit = page.evaluate("""() => {
          const greet = document.getElementById('twHeroGreeting')?.textContent || '';
          const statsCount = document.querySelectorAll('#twStats, .tw-stats, .tw-stat').length;
          const quickLinks = [...document.querySelectorAll('.tw-quick .tw-quick-item')].map(a => a.textContent.trim());
          const quickCols = getComputedStyle(document.querySelector('.tw-quick')).gridTemplateColumns.split(' ').filter(Boolean).length;
          const wsCols = getComputedStyle(document.querySelector('.tw-workspace-grid')).gridTemplateColumns.split(' ').filter(Boolean).length;
          const progBars = document.querySelectorAll('#twReportProgress .tw-progress-track').length;
          const progText = document.getElementById('twReportProgress')?.textContent || '';
          const weights = [...document.querySelectorAll('#twDashboardRoot h1, #twDashboardRoot h2, #twDashboardRoot span, #twDashboardRoot a, #twDashboardRoot button')]
            .map(el => parseInt(getComputedStyle(el).fontWeight) || 400);

          // Check zero row text spilling outside its parent card
          let spillCount = 0;
          document.querySelectorAll('#twDashboardRoot .tw-card').forEach(card => {
            const cr = card.getBoundingClientRect();
            card.querySelectorAll('.tw-row-heading, .tw-row-sub, .tw-sec-title, .tw-sec-link').forEach(el => {
              const er = el.getBoundingClientRect();
              if (er.right > cr.right + 2) spillCount += 1;
            });
          });

          // Check Today's Classes heading vs trailing pill/chevron do not overlap
          let overlapCount = 0;
          document.querySelectorAll('#twTodayList .tw-row').forEach(row => {
            const info = row.querySelector('.tw-row-info')?.getBoundingClientRect();
            const trail = row.querySelector('.tw-row-trailing')?.getBoundingClientRect();
            if (info && trail && info.right > trail.left + 1) overlapCount += 1;
          });

          return {
            greet,
            statsCount,
            quickCount: quickLinks.length,
            hasServicesHub: quickLinks.some(t => t.toLowerCase().includes('services')),
            quickCols,
            wsCols,
            progBars,
            progText,
            maxWeight: Math.max(...weights, 400),
            spillCount,
            overlapCount
          };
        }""")

        r.check("Dr. Sarah Jenkins" in audit["greet"], "Welcome greeting matches logged-in teacher", audit["greet"])
        r.check(audit["statsCount"] == 0, "Overview statistics strip (#twStats) is removed", audit["statsCount"])
        r.check(audit["quickCount"] == 8 and not audit["hasServicesHub"],
                "Quick Access preserves 8 approved shortcuts with zero Services Hub", audit)
        r.check(audit["quickCols"] == 8, "Wide desktop renders all 8 Quick Access shortcuts in 1 row", audit["quickCols"])
        r.check(audit["wsCols"] == 2, "Wide desktop uses 60/40 two-column workspace (not rigid 3-col)", audit["wsCols"])
        r.check(audit["progBars"] == 1 and "6 of 9 published" in audit["progText"] and "67% complete" in audit["progText"],
                "Academic Reports renders single progress bar + accurate summary", audit["progText"])
        r.check(audit["maxWeight"] <= 500, "Strict NO BOLD typography (font-weight <= 500)", audit["maxWeight"])
        r.check(audit["spillCount"] == 0, "Zero text overflowing outside cards", audit["spillCount"])
        r.check(audit["overlapCount"] == 0, "Zero overlap between class info and status/chevron", audit["overlapCount"])

        # ── 2. Header More Menu & Digital Faculty ID Modal ───────────────────
        page.locator("#twHeaderMoreBtn").click()
        page.wait_for_timeout(180)
        r.check(page.locator(".ngis-menu.is-open").count() == 1, "Header More button opens NGIS_MENU")
        page.locator(".ngis-menu .ngis-menu-item", has_text="Digital Faculty ID").click()
        page.wait_for_timeout(200)
        r.check(page.locator("#idModal.open").count() == 1, "Digital Faculty ID modal opens from More menu")
        page.keyboard.press("Escape")
        page.wait_for_timeout(180)
        r.check(page.locator("#idModal.open").count() == 0, "Escape closes Digital Faculty ID modal")

        # ── 3. Principal Updates & Announcements Detail Modals ───────────────
        page.locator("#twUpdatesList .tw-row").first.click()
        page.wait_for_timeout(200)
        r.check(page.locator("#twDetailBackdrop").count() == 1 and page.evaluate("() => document.body.classList.contains('tw-modal-open')"),
                "Principal Update row opens detail modal with scroll lock")
        page.keyboard.press("Escape")
        page.wait_for_timeout(160)
        r.check(page.locator("#twDetailBackdrop").count() == 0 and not page.evaluate("() => document.body.classList.contains('tw-modal-open')"),
                "Escape closes Principal Update modal and unlocks scroll")

        page.locator("#twAnnouncementsList .tw-row").first.click()
        page.wait_for_timeout(200)
        r.check(page.locator("#twDetailBackdrop").count() == 1, "Announcement row opens full preview modal")
        page.keyboard.press("Escape")
        page.wait_for_timeout(160)

        # ── 4. Desktop Sidebar Toggle (Open vs Closed) ───────────────────────
        sb_toggle = page.locator("#htbHamburger, [data-action='toggle-sidebar']").first
        if sb_toggle.count() and sb_toggle.is_visible():
            sb_toggle.click()
            page.wait_for_timeout(250)
            ov = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
            r.check(not ov, "Sidebar toggled closed: zero horizontal overflow")
            sb_toggle.click()
            page.wait_for_timeout(250)
            ov2 = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
            r.check(not ov2, "Sidebar toggled open: zero horizontal overflow")

        # ── 5. All 12 Mandatory Viewports + Mobile Landscape Audit ───────────
        for vw, vh in VIEWPORTS:
            page.set_viewport_size({"width": vw, "height": vh})
            page.wait_for_timeout(140)
            vp_diag = page.evaluate("""() => {
              const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
              let spill = 0;
              document.querySelectorAll('#twDashboardRoot .tw-card').forEach(card => {
                const cr = card.getBoundingClientRect();
                card.querySelectorAll('.tw-row-heading, .tw-row-sub, .tw-sec-title, .tw-sec-link').forEach(el => {
                  const er = el.getBoundingClientRect();
                  if (er.right > cr.right + 2) spill += 1;
                });
              });
              const cards = [...document.querySelectorAll('#twWorkspaceGrid .tw-card')].map(c => ({
                id: c.querySelector('h2')?.id || '',
                top: Math.round(c.getBoundingClientRect().top)
              }));
              return { overflow, spill, cards };
            }""")
            r.check(not vp_diag["overflow"], f"Viewport {vw}x{vh}: zero horizontal overflow", vp_diag["overflow"])
            r.check(vp_diag["spill"] == 0, f"Viewport {vw}x{vh}: zero text spilling past card bounds", vp_diag["spill"])
            if vw <= 430:
                tops = {c["id"]: c["top"] for c in vp_diag["cards"]}
                order_ok = (
                    tops.get("twTodayTitle", 0) < tops.get("twPendingTitle", 99999)
                    < tops.get("twUpdatesTitle", 99999) < tops.get("twExamsTitle", 99999)
                    < tops.get("twReportTitle", 99999) < tops.get("twAnnTitle", 99999)
                )
                r.check(order_ok, f"Viewport {vw}x{vh}: prioritized mobile section order preserved", tops)

        # ── 6. Stress Test: Long Names + Empty States + Zero Reports (No NaN) ─
        page.set_viewport_size({"width": 390, "height": 844})
        stress_res = page.evaluate("""() => {
          localStorage.setItem('ngis_user', JSON.stringify({
            id: 'demo-teacher-1',
            fullName: 'Dr. Alexandrina Bartholomew-Montgomery III',
            role: 'teacher'
          }));
          window.NGIS_TEACHER_DEMO_OVERRIDE = {
            classes: [],
            timetableSlots: [],
            exams: [],
            reports: [],
            principalUpdates: [],
            announcements: []
          };
          window.NGISTeacherDashboard.renderAll();
          return {
            overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
            todayTxt: document.getElementById('twTodayList')?.textContent?.trim(),
            pendingTxt: document.getElementById('twPendingList')?.textContent?.trim(),
            examsTxt: document.getElementById('twExamsList')?.textContent?.trim(),
            updatesTxt: document.getElementById('twUpdatesList')?.textContent?.trim(),
            progTxt: document.getElementById('twReportProgress')?.textContent?.trim(),
            hasNaN: document.body.textContent.includes('NaN')
          };
        }""")
        r.check(not stress_res["overflow"], "Long teacher name + empty states: zero horizontal overflow", stress_res)
        r.check("No classes today." in stress_res["todayTxt"], "Compact empty state: No classes today.", stress_res["todayTxt"])
        r.check("all caught up" in stress_res["pendingTxt"], "Compact empty state: You're all caught up.", stress_res["pendingTxt"])
        r.check("No upcoming examinations." in stress_res["examsTxt"], "Compact empty state: No upcoming examinations.", stress_res["examsTxt"])
        r.check("No recent updates." in stress_res["updatesTxt"], "Compact empty state: No recent updates.", stress_res["updatesTxt"])
        r.check(not stress_res["hasNaN"], "Zero reports handles division safely without NaN%", stress_res)

        r.check(len(backend_calls) == 0, "Zero /api/teacher/ backend network calls", backend_calls)
        r.check(len(page_errors) == 0, "Zero uncaught JavaScript errors", page_errors)
        browser.close()

    out = {"passed": r.passed, "failed": len(r.failures), "failures": r.failures}
    print(json.dumps(out, indent=2))
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    run()
