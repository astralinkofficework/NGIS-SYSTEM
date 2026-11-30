import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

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
  const header = document.querySelector('.tp-page-header, .exw-head');
  const h1 = h1s[0] || null;
  const row = h1 ? h1.closest('.tp-title-row, .exw-head') : null;
  const iconWrap = row ? row.querySelector('.tp-title-icon, [data-ngis-icon], .tp-outline-icon, svg') : (h1 ? h1.querySelector('[data-ngis-icon], svg') : null);
  const svg = iconWrap ? (iconWrap.tagName.toLowerCase() === 'svg' ? iconWrap : iconWrap.querySelector('svg')) : null;
  const actions = header ? header.querySelector('.tp-page-actions, .exw-actions') : null;

  const rect = el => el ? {
    top: Math.round(el.getBoundingClientRect().top * 100) / 100,
    bottom: Math.round(el.getBoundingClientRect().bottom * 100) / 100,
    left: Math.round(el.getBoundingClientRect().left * 100) / 100,
    width: Math.round(el.getBoundingClientRect().width * 100) / 100,
    height: Math.round(el.getBoundingClientRect().height * 100) / 100,
    centerY: Math.round((el.getBoundingClientRect().top + el.getBoundingClientRect().height / 2) * 100) / 100,
  } : null;

  const hr = rect(h1);
  const ir = rect(iconWrap);
  const sr = rect(svg);
  const ar = rect(actions);
  const hdr = rect(header);

  const h1cs = h1 ? getComputedStyle(h1) : null;
  const ics = iconWrap ? getComputedStyle(iconWrap) : null;
  const hdrcs = header ? getComputedStyle(header) : null;

  return {
    vw,
    h1Count: h1s.length,
    h1Text: h1 ? h1.textContent.trim().slice(0, 60) : null,
    headerClass: header ? header.className : null,
    headerHtml: header ? header.outerHTML.slice(0, 260) : null,
    headerAlignItems: hdrcs ? hdrcs.alignItems : null,
    headerBorderBottom: hdrcs ? `${hdrcs.borderBottomWidth} ${hdrcs.borderBottomStyle}` : null,
    h1Rect: hr,
    h1Style: h1cs ? { fontSize: h1cs.fontSize, lineHeight: h1cs.lineHeight, fontWeight: h1cs.fontWeight, marginTop: h1cs.marginTop, marginBottom: h1cs.marginBottom, padding: `${h1cs.paddingTop} ${h1cs.paddingBottom}` } : null,
    iconWrapClass: iconWrap ? iconWrap.className : null,
    iconRect: ir,
    svgRect: sr,
    iconStyle: ics ? { display: ics.display, width: ics.width, height: ics.height, alignItems: ics.alignItems, verticalAlign: ics.verticalAlign, marginTop: ics.marginTop, marginBottom: ics.marginBottom, position: ics.position, top: ics.top } : null,
    deltaIconVsH1: (ir && hr) ? Math.round((ir.centerY - hr.centerY) * 100) / 100 : null,
    deltaSvgVsH1: (sr && hr) ? Math.round((sr.centerY - hr.centerY) * 100) / 100 : null,
    deltaActionsVsHeader: (ar && hdr) ? Math.round((ar.centerY - hdr.centerY) * 100) / 100 : null,
    actionsRect: ar,
    headerRect: hdr,
    hasTpCss: !!document.querySelector('link[href*="teacher-portal.css"]'),
  };
}"""

def main():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for vp_name, vp in [("desktop", {"width": 1440, "height": 900}), ("tablet", {"width": 768, "height": 1024}), ("mobile", {"width": 375, "height": 812})]:
            ctx = browser.new_context(viewport=vp)
            ctx.add_init_script(AUTH_SCRIPT)
            page = ctx.new_page()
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
            ctx.close()
        browser.close()

    for r in results:
        if r["vp"] == "desktop" or abs(r.get("deltaSvgVsH1") or 0) > 1.5 or not r["iconRect"] or r["h1Count"] != 1:
            print(f"[{r['vp']:7}] {r['page']:48} h1={r['h1Count']} dIcon={r['deltaIconVsH1']} dSvg={r['deltaSvgVsH1']} dAct={r['deltaActionsVsHeader']} hdrAlign={r['headerAlignItems']} h1={r['h1Style']} icon={r['iconWrapClass']} tpCss={r['hasTpCss']}")
            if not r["iconRect"]:
                print("   NO ICON IN HEADER! hdr=", r["headerHtml"])

    with open("scratch/teacher_alignment_before.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    main()
