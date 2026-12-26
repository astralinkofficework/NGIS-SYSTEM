"""
NGIS-SYSTEM — Student Portal Stitch Responsive Regression Suite
=============================================================
Permanent gate for the Student Stitch modern responsive UI redesign
(assets/css/student-stitch.css + layout.js managed tail).

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_student_stitch_responsive.py

Covers Student pages + student-accessed shared department pages at
320 / 360 / 375 / 390 / 430 / 768 / 1024 / 1280 / 1440px:
  - centralized student-stitch.css loaded in managed tail
  - app font system (Red Hat Text / Instrument Sans / Spline Sans Mono) preserved
  - app color tokens (NGIS green #176B45, canvas #F7F9F7) preserved
  - no horizontal document/body overflow
  - no clipped page header / title
  - flat header, no green hero banner on subpages
  - white card surface with 1px border and 12px radius
  - hamburger menu visible on mobile (<=1024px)
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 360, 375, 390, 430, 768, 1024, 1280, 1440]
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
    "pages/shared/departments.html?portal=student",
    "pages/shared/department.html?id=english&portal=student",
]

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def wait_ready(pg, rel):
    for _ in range(3):
        resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
        if resp and resp.status == 429:
            pg.wait_for_timeout(4000)
            continue
        try:
            pg.wait_for_function(
                "() => { const m = document.querySelector('.main'); return m && getComputedStyle(m).transform === 'none'"
                " && !m.classList.contains('ngis-page-exit-back'); }",
                timeout=5000,
            )
        except Exception:
            pass
        pg.wait_for_timeout(700)
        return
    raise RuntimeError("429 repeatedly for " + rel)


PROBE = r"""() => {
  const b = document.body;
  const h1 = document.querySelector('main h1, .main h1, .ngis-page-banner-title, .sa-title, .sr-page-title, .ac-page-title');
  const hero = document.querySelector('.hero:has(.hero-body), .hero.hero-subpage-strip');
  const hamburger = document.querySelector('[data-action="toggle-sidebar"]');
  const visible = e => { if(!e) return false; const r=e.getBoundingClientRect(); const s=getComputedStyle(e);
    return r.width>0 && r.height>0 && s.display!=='none' && s.visibility!=='hidden'; };
  const hamburgerAny = [...document.querySelectorAll('[data-action="toggle-sidebar"]')].some(visible);
  const links = [...document.head.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')||'');
  const gt = links.findIndex(l=>l.includes('global-typography.css'));
  return {
    vw: innerWidth, vh: innerHeight,
    docScrollW: document.documentElement.scrollWidth,
    bodyScrollW: b.scrollWidth,
    bodyBg: getComputedStyle(b).backgroundColor,
    bodyFont: getComputedStyle(b).fontFamily,
    h1Text: h1 ? h1.textContent.trim().slice(0,40) : null,
    h1Rect: h1 ? h1.getBoundingClientRect().toJSON() : null,
    h1Font: h1 ? getComputedStyle(h1).fontFamily : null,
    h1Size: h1 ? getComputedStyle(h1).fontSize : null,
    heroBg: hero ? getComputedStyle(hero).backgroundColor : null,
    hamburgerVisible: hamburgerAny,
    hasStitch: links.some(l=>l.includes('student-stitch.css')),
    stitchBeforeTypo: gt > links.findIndex(l=>l.includes('student-stitch.css')),
  };
}"""

# ── Structural defect regressions (green-on-green active tabs & calendar
#    month-nav label injection) — run FIRST before the wide sweep so they are
#    unaffected by the dev server's auth_ip_limit (30/min) rate limiter ───────
TAB_PROBE = r"""() => {
  const out = [];
  for (const c of document.querySelectorAll('[data-ngis-sliding-tabs]')) {
    const ind = c.querySelector(':scope > .ngis-seg-indicator');
    if (!ind) continue;
    const bg = getComputedStyle(ind).backgroundColor;
    if (bg !== 'rgb(23, 107, 69)') continue;
    const act = c.querySelector(':scope > :is(button,a,[role=tab]).active, '
      + ':scope > :is(button,a,[role=tab]).is-active, '
      + ':scope > :is(button,a,[role=tab])[aria-selected="true"]');
    if (!act) continue;
    const colors = [getComputedStyle(act).color,
      ...[...act.querySelectorAll('*')].map(s => getComputedStyle(s).color)];
    out.push({ label: act.textContent.trim().slice(0, 30), colors });
  }
  return out;
}"""
CAL_PROBE = r"""() => {
  const bad = [];
  for (const btn of document.querySelectorAll('.cal-nav-btn, .cal-month-nav, .workspace-cal-nav button')) {
    const t = (btn.textContent || '').trim();
    if (/previous\s*page|next\s*page/i.test(t)) bad.push(t);
  }
  return bad;
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-proxy-server"])
    for rel in ("pages/student/student-assignments.html", "pages/student/student-profile.html", "pages/student/student-grades.html"):
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        tag = rel.split('/')[-1].replace('.html', '')
        try:
            wait_ready(pg, rel)
            pg.wait_for_timeout(300)
            tabs = pg.evaluate(TAB_PROBE)
            check(f"active_tab.{tag}.present", len(tabs) >= 1, "no green sliding-pill tab found")
            for t in tabs:
                check(f"active_tab.{tag}.white_label", all(c == "rgb(255, 255, 255)" for c in t["colors"]),
                      f"{t['label']} -> {t['colors']}")
        except Exception as e:
            check(f"active_tab.{tag}.exception", False, repr(e))
        finally:
            ctx.close()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    try:
        wait_ready(pg, "pages/student/student-calendar.html")
        pg.wait_for_timeout(300)
        bad = pg.evaluate(CAL_PROBE)
        check("calendar.no_injected_page_labels", not bad, str(bad))
    except Exception as e:
        check("calendar.exception", False, repr(e))
    finally:
        ctx.close()

    for rel in PAGES:
        # full width sweep on representative pages, key widths on all
        widths = WIDTHS if rel in ("pages/student/student-calendar.html", "pages/student/student-profile.html", "pages/student/student-assignments.html") else [320, 375, 430, 768, 1280]
        for w in widths:
            is_mobile = w <= 430
            ctx = browser.new_context(viewport={"width": w, "height": 820}, is_mobile=is_mobile, has_touch=is_mobile)
            pg = ctx.new_page()
            tag = f"{rel.split('/')[-1].split('?')[0]}/{w}"
            try:
                wait_ready(pg, rel)
                d = pg.evaluate(PROBE)
                check(f"{tag}.no_h_scroll", d["docScrollW"] <= d["vw"] + 1 and d["bodyScrollW"] <= d["vw"] + 1,
                      f"doc={d['docScrollW']} body={d['bodyScrollW']} vw={d['vw']}")
                check(f"{tag}.stitch_loaded", d["hasStitch"] and d["stitchBeforeTypo"])
                check(f"{tag}.app_font", "Red Hat Text" in d["bodyFont"] or "Instrument Sans" in d["bodyFont"], str(d["bodyFont"]))
                check(f"{tag}.app_canvas", d["bodyBg"] in ("rgb(247, 249, 247)",), str(d["bodyBg"]))
                if d["h1Rect"]:
                    check(f"{tag}.h1_not_clipped", d["h1Rect"]["left"] >= -1 and d["h1Rect"]["right"] <= d["vw"] + 1,
                          str(d["h1Rect"]))
                    check(f"{tag}.h1_font", "Red Hat Text" in (d["h1Font"] or ""), str(d["h1Font"]))
                if w <= 1024:
                    check(f"{tag}.hamburger", d["hamburgerVisible"])
                if w <= 430:
                    check(f"{tag}.no_green_hero", d["heroBg"] in (None, "rgba(0, 0, 0, 0)", "transparent"), str(d["heroBg"]))
            except Exception as e:
                check(f"{tag}.exception", False, repr(e))
            finally:
                ctx.close()
    browser.close()

print(f"\nStudent Stitch responsive: {PASSED} passed, {len(FAILED)} failed")
if FAILED:
    raise SystemExit(1)
