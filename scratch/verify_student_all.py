"""Full Student Portal coverage probe (presentation + responsive sanity).
Runs all student-accessible pages across 320/390/768/1024/1440px with one
navigation per page (viewport resize between checks)."""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 390, 768, 1024, 1440]
PAGES = [
    "pages/student/student.html",
    "pages/student/student-calendar.html",
    "pages/student/student-timetable.html",
    "pages/student/student-notebook.html",
    "pages/student/student-assignments.html",
    "pages/student/student-exams.html",
    "pages/student/student-grades.html",
    "pages/student/student-profile.html",
    "pages/student/student-notifications.html",
    "pages/student/student-services.html",
    "pages/student/student-lost-found.html",
    "pages/student/student-announcements.html",
    "pages/shared/departments.html?portal=student",
    "pages/shared/department.html?id=english&portal=student",
    "pages/shared/department.html?id=khmer&portal=student",
    "pages/shared/department.html?id=chinese&portal=student",
    "pages/shared/lessons.html?portal=student",
    "pages/shared/lesson-details.html?id=m1&portal=student",
    "pages/shared/announcements.html?portal=student",
    "pages/shared/help-support.html?portal=student",
]

PROBE = r"""() => {
  const b = document.body;
  const h1 = document.querySelector('main h1, .main h1, .ngis-page-banner-title, .sa-title, .sr-page-title, .ac-page-title');
  const hero = document.querySelector('.hero:has(.hero-body), .hero.hero-subpage-strip');
  const banner = document.querySelector('.ngis-page-banner');
  const hamburger = [...document.querySelectorAll('[data-action="toggle-sidebar"]')].some(e => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
  });
  const links = [...document.head.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href') || '');
  const gt = links.findIndex(l => l.includes('global-typography.css'));
  const ss = links.findIndex(l => l.includes('student-stitch.css'));
  // Detect clipped (non-scrollable) tab bars
  const clippedTabs = [];
  for (const tablist of document.querySelectorAll('[data-ngis-sliding-tabs], .sa-tabs, .ann-cat-nav')) {
    const r = tablist.getBoundingClientRect();
    let sc = 'visible', anc = tablist;
    while (anc && anc !== document.body) {
      sc = getComputedStyle(anc).overflowX;
      if (sc === 'auto' || sc === 'scroll') break;
      anc = anc.parentElement;
    }
    if (sc === 'auto' || sc === 'scroll') continue;
    const kids = [...tablist.querySelectorAll(':scope > button, :scope > a')];
    for (const k of kids) {
      const kr = k.getBoundingClientRect();
      if (kr.right > r.right + 2 || kr.left < r.left - 2) clippedTabs.push(k.textContent.trim().slice(0, 24));
    }
  }
  return {
    vw: innerWidth,
    docScrollW: document.documentElement.scrollWidth,
    bodyScrollW: b.scrollWidth,
    bodyFont: getComputedStyle(b).fontFamily,
    bodyBg: getComputedStyle(b).backgroundColor,
    h1Text: h1 ? h1.textContent.trim().slice(0, 40) : null,
    h1Rect: h1 ? h1.getBoundingClientRect().toJSON() : null,
    heroBg: hero ? getComputedStyle(hero).backgroundColor : null,
    bannerBg: banner ? getComputedStyle(banner).backgroundColor : null,
    bannerBorder: banner ? getComputedStyle(banner).borderTopWidth : null,
    hamburger,
    hasStitch: ss >= 0,
    stitchBeforeTypo: gt > ss,
    clippedTabs,
  };
}"""

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-proxy-server"])
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    for rel in PAGES:
        errs.clear()
        for attempt in range(3):
            resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=20000)
            if resp and resp.status == 429:
                pg.wait_for_timeout(4000)
                continue
            break
        pg.wait_for_timeout(900)
        for w in WIDTHS:
            pg.set_viewport_size({"width": w, "height": 860})
            pg.wait_for_timeout(450)
            tag = f"{rel.split('/')[-1].split('?')[0]}/{w}"
            d = pg.evaluate(PROBE)
            check(f"{tag}.no_h_scroll", d["docScrollW"] <= d["vw"] + 1 and d["bodyScrollW"] <= d["vw"] + 1,
                  f"doc={d['docScrollW']} body={d['bodyScrollW']} vw={d['vw']}")
            check(f"{tag}.stitch_loaded", d["hasStitch"] and d["stitchBeforeTypo"])
            check(f"{tag}.app_font", "Red Hat Text" in d["bodyFont"] or "Instrument Sans" in d["bodyFont"], str(d["bodyFont"]))
            check(f"{tag}.app_canvas", d["bodyBg"] in ("rgb(247, 249, 247)",), str(d["bodyBg"]))
            check(f"{tag}.h1_present", bool(d["h1Text"]))
            if d["h1Rect"]:
                check(f"{tag}.h1_not_clipped", d["h1Rect"]["left"] >= -1 and d["h1Rect"]["right"] <= d["vw"] + 1,
                      str(d["h1Rect"]))
            if w <= 1024:
                check(f"{tag}.hamburger", d["hamburger"])
            if w <= 430 and rel != "pages/student/student.html":
                check(f"{tag}.no_green_hero", d["heroBg"] in (None, "rgba(0, 0, 0, 0)", "transparent"), str(d["heroBg"]))
            check(f"{tag}.flat_page_banner", d["bannerBg"] in (None, "rgba(0, 0, 0, 0)", "transparent"), str(d["bannerBg"]))
            check(f"{tag}.no_clipped_tabs", not d["clippedTabs"], str(d["clippedTabs"]))
        check(f"{rel}.no_page_errors", not errs, str(errs[:3]))
    ctx.close()
    browser.close()

print(f"\nStudent Portal full coverage: {PASSED} passed, {len(FAILED)} failed")
if FAILED:
    raise SystemExit(1)
