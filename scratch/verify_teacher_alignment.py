import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ART_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

PAGES = [
    "/pages/teacher/teacher.html",
    "/pages/teacher/teacher-roster.html",
    "/pages/teacher/teacher-student-profile.html",
    "/pages/teacher/teacher-submissions.html",
    "/pages/teacher/teacher-reports.html",
    "/pages/teacher/teacher-lessons.html",
    "/pages/teacher/teacher-exams.html",
    "/pages/teacher/teacher-calendar.html",
    "/pages/teacher/teacher-timetable.html",
    "/pages/teacher/teacher-services.html",
    "/pages/teacher/teacher-lost-found.html",
    "/pages/teacher/teacher-notifications.html",
    "/pages/teacher/teacher-profile.html",
    "/pages/shared/announcements.html?portal=teacher",
    "/pages/shared/departments.html?portal=teacher",
    "/pages/shared/department.html?id=khmer&portal=teacher",
    "/pages/shared/lessons.html?portal=teacher",
]

AUTH_SCRIPT = """
localStorage.setItem('ngis-auth-session', JSON.stringify({
  token: 'dev-teacher-token',
  user: {
    id: 'TCH-2024-042',
    email: 'sarah.jenkins@ngis.edu.kh',
    name: 'Dr. Sarah Jenkins',
    role: 'teacher',
    portal: 'teacher',
    campus: 'Main Campus',
    department: 'Science'
  }
}));
localStorage.setItem('ngis-theme', 'light');
"""

EVAL_JS = """() => {
  const vw = window.innerWidth;
  const h1s = Array.from(document.querySelectorAll('h1')).filter(el => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
  });
  const h1 = h1s[0] || null;
  const header = h1 ? h1.closest('.tp-page-header, .exw-head') : document.querySelector('.tp-page-header, .exw-head');
  const heading = header ? header.querySelector('.tp-page-heading') : null;
  const row = h1 ? h1.closest('.tp-title-row, .exw-head') : null;
  const iconWrap = row ? row.querySelector('.tp-title-icon, [data-ngis-icon], svg') : null;
  const svg = iconWrap ? (iconWrap.tagName.toLowerCase() === 'svg' ? iconWrap : iconWrap.querySelector('svg')) : null;
  const actions = header ? header.querySelector('.tp-page-actions, .exw-actions') : null;

  const rect = el => el ? {
    top: Math.round(el.getBoundingClientRect().top * 100) / 100,
    left: Math.round(el.getBoundingClientRect().left * 100) / 100,
    width: Math.round(el.getBoundingClientRect().width * 100) / 100,
    height: Math.round(el.getBoundingClientRect().height * 100) / 100,
    centerY: Math.round((el.getBoundingClientRect().top + el.getBoundingClientRect().height / 2) * 100) / 100,
  } : null;

  const hr = rect(h1);
  const hgr = rect(heading);
  const ir = rect(iconWrap);
  const sr = rect(svg);
  const ar = rect(actions);
  const hdr = rect(header);

  const h1cs = h1 ? getComputedStyle(h1) : null;
  const hdrcs = header ? getComputedStyle(header) : null;
  const rowcs = row ? getComputedStyle(row) : null;

  return {
    vw,
    h1Count: h1s.length,
    hasHeader: !!header,
    headerBorderBottom: hdrcs ? `${hdrcs.borderBottomWidth} ${hdrcs.borderBottomStyle}` : null,
    headerAlignItems: hdrcs ? hdrcs.alignItems : null,
    rowAlignItems: rowcs ? rowcs.alignItems : null,
    h1Style: h1cs ? { fontSize: h1cs.fontSize, lineHeight: h1cs.lineHeight, fontWeight: h1cs.fontWeight, marginBottom: h1cs.marginBottom } : null,
    iconW: ir ? ir.width : null,
    iconH: ir ? ir.height : null,
    svgW: sr ? sr.width : null,
    svgH: sr ? sr.height : null,
    deltaIconVsH1: (ir && hr) ? Math.round((ir.centerY - hr.centerY) * 100) / 100 : null,
    deltaSvgVsH1: (sr && hr) ? Math.round((sr.centerY - hr.centerY) * 100) / 100 : null,
    deltaActionsVsHeading: (ar && hgr) ? Math.round((ar.centerY - hgr.centerY) * 100) / 100 : null,
    overflowX: document.documentElement.scrollWidth > window.innerWidth + 2,
  };
}"""

def main():
    results = []
    console_errors = []
    shots = [
        ("desktop", "/pages/teacher/teacher.html", f"{ART_DIR}/after_tp_align_desktop_dash.png"),
        ("desktop", "/pages/teacher/teacher-reports.html", f"{ART_DIR}/after_tp_align_desktop_reports.png"),
        ("desktop", "/pages/teacher/teacher-student-profile.html", f"{ART_DIR}/after_tp_align_desktop_student_profile.png"),
        ("desktop", "/pages/shared/lessons.html?portal=teacher", f"{ART_DIR}/after_tp_align_desktop_lessons_shared.png"),
        ("tablet", "/pages/teacher/teacher-submissions.html", f"{ART_DIR}/after_tp_align_tablet_submissions.png"),
        ("mobile", "/pages/teacher/teacher-exams.html", f"{ART_DIR}/after_tp_align_mobile_exams.png"),
        ("mobile", "/pages/teacher/teacher.html", f"{ART_DIR}/after_tp_align_mobile_dash.png"),
    ]
    shot_map = {(vp, p): out for vp, p, out in shots}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for vp_name, vp in [("desktop", {"width": 1440, "height": 900}), ("tablet", {"width": 768, "height": 1024}), ("mobile", {"width": 375, "height": 812})]:
            ctx = browser.new_context(viewport=vp)
            ctx.add_init_script(AUTH_SCRIPT)
            page = ctx.new_page()
            page.on("console", lambda m: console_errors.append(f"{vp_name}:{page.url}:{m.text}") if m.type == "error" else None)
            for path in PAGES:
                try:
                    page.goto(BASE + path, wait_until="networkidle", timeout=15000)
                except Exception:
                    page.goto(BASE + path, wait_until="domcontentloaded", timeout=15000)
                page.wait_for_timeout(300)
                info = page.evaluate(EVAL_JS)
                info["page"] = path
                info["vp"] = vp_name
                results.append(info)
                if (vp_name, path) in shot_map:
                    page.screenshot(path=shot_map[(vp_name, path)], clip={"x": 0, "y": 0, "width": vp["width"], "height": 340})
            ctx.close()
        browser.close()

    failures = []
    for r in results:
        bad = (
            r["h1Count"] != 1
            or not r["hasHeader"]
            or r["deltaSvgVsH1"] is None
            or abs(r["deltaSvgVsH1"]) > 1.0
            or r["svgW"] != 24
            or r["svgH"] != 24
            or r["h1Style"]["marginBottom"] != "0px"
            or (r["vp"] in ("desktop", "tablet") and r["deltaActionsVsHeading"] is not None and abs(r["deltaActionsVsHeading"]) > 1.0)
            or not str(r["headerBorderBottom"]).startswith("1px solid")
        )
        status = "FAIL" if bad else "PASS"
        if bad:
            failures.append(r)
        if bad or r["vp"] == "desktop":
            print(f"[{status}] [{r['vp']:7}] {r['page']:48} dSvg={r['deltaSvgVsH1']} dActVsHead={r['deltaActionsVsHeading']} mb={r['h1Style']['marginBottom']} fs={r['h1Style']['fontSize']} border={r['headerBorderBottom']}")

    print(f"\nSUMMARY: total={len(results)} failures={len(failures)} console_errors={len(console_errors)}")
    if console_errors:
        print("CONSOLE ERRORS:", console_errors[:10])
    with open("scratch/teacher_alignment_after.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    main()
