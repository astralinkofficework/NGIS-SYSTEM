"""
Probe: verify the global pagination normalizer applied the canonical design
(gray pills "Previous", green active number, "Next Page") across all pages.
"""
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT / "pages"

# Pages known to contain pagination controls (from the earlier inventory)
TARGETS = [
    "teacher/teacher-roster.html",
    "teacher/teacher-reports.html",
    "teacher/teacher-submissions.html",
    "teacher/teacher-lessons.html",
    "teacher.html",
    "student/student-assignments.html",
    "student/student-lost-found.html",
    "admin/admin-assignments.html",
    "admin/admin-campus.html",
    "admin/admin-classes.html",
    "admin/admin-grade-release.html",
    "admin/admin-lessons.html",
    "admin/admin-logs.html",
    "admin/admin-lost-found.html",
    "admin/admin-news.html",
    "admin/admin-services.html",
    "principal/principal-classes.html",
    "principal/principal-departments.html",
    "principal/principal-reports.html",
    "principal/principal-services.html",
]

BASE = "http://127.0.0.1:3000/pages/"

JS_PROBE = """
() => {
  const out = { normalized: 0, activeOk: false, prevLabel: null, nextLabel: null,
                unnormalized: [], activeBg: null, chevrons: 0 };
  const btns = document.querySelectorAll('.ngis-pag-btn');
  out.normalized = btns.length;
  const prev = document.querySelector('.ngis-pag-prev');
  const next = document.querySelector('.ngis-pag-next');
  if (prev) out.prevLabel = prev.textContent.replace(/\\s+/g, ' ').trim();
  if (next) out.nextLabel = next.textContent.replace(/\\s+/g, ' ').trim();
  out.chevrons = document.querySelectorAll('.ngis-pag-btn svg.ngis-pag-chevron').length;
  const act = document.querySelector('.ngis-pag-btn.is-active, .ngis-pag-btn.active, .ngis-pag-btn.current');
  if (act) {
    out.activeOk = true;
    out.activeBg = getComputedStyle(act).backgroundColor;
  }
  // Any leftover pagination-looking controls NOT carrying the canonical class?
  const all = document.querySelectorAll(
    "button, a, [role='button'], [class*='page-btn' i], [class*='page-link' i], [class*='page-num' i]");
  for (const el of all) {
    if (el.closest('.ngis-pagination-wrapper') || el.closest('[data-ngis-pag-skip]')) continue;
    if (el.closest('.hero-topbar')) continue; // topbar badges are not pagination
    const t = (el.textContent || '').replace(/\\s+/g, ' ').trim();
    const isPagLike = /^\\d{1,4}$/.test(t) || /^(prev(ious)?|next)(\\s+page)?$/i.test(t);
    if (isPagLike && !el.classList.contains('ngis-pag-btn')) {
      out.unnormalized.push(t + ' | ' + el.tagName + '.' + el.className);
    }
  }
  return out;
}
"""

def main():
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        for target in TARGETS:
            url = BASE + target
            try:
                page.goto(url, wait_until="networkidle", timeout=25000)
            except Exception:
                page.goto(url, wait_until="load", timeout=25000)
            page.wait_for_timeout(400)  # allow normalizer pass
            try:
                res = page.evaluate(JS_PROBE)
            except Exception as e:
                res = {"error": str(e)}
            results[target] = res
        browser.close()

    print(f"{'PAGE':45} {'BTNS':>4} {'ACT':>4} {'CHEV':>4}  PREV / NEXT  UNNORMALIZED")
    issues = 0
    for k, v in results.items():
        if "error" in v:
            print(f"{k:45} ERROR: {v['error'][:80]}")
            issues += 1
            continue
        un = v["unnormalized"]
        flag = "" if not un else "  <-- CHECK"
        if flag:
            issues += 1
        print(f"{k:45} {v['normalized']:>4} {str(v['activeOk']):>4} {v['chevrons']:>4}  "
              f"{str(v['prevLabel'])[:9]} / {str(v['nextLabel'])[:9]}  {len(un)}{flag}")
        for u in un[:3]:
            print(f"    leftover: {u[:110]}")
        if v["activeBg"] and v["activeBg"] not in ("rgb(23, 107, 69)",):
            print(f"    active bg = {v['activeBg']} (expected rgb(23, 107, 69))")

    print(f"\nPages with issues: {issues}/{len(TARGETS)}")

if __name__ == "__main__":
    main()
