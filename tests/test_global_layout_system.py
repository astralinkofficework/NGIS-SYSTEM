"""
NGIS-SYSTEM — Global Layout, Alignment & Border System Regression Suite
======================================================================
Permanent gate for design-tokens.css §9 + assets/css/global-layout-system.css
+ layout.js managed tail coordinator.

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_global_layout_system.py

Covers all 5 portals + shared pages at 320 / 768 / 1024 / 1440px:
  - centralized global-layout-system.css loaded after global-filter-bar.css
  - canonical layout/radius tokens present on :root
  - shared centered container (max-width 1168px, symmetric gutters)
  - h1 left-aligned with content column (no centering / clipping)
  - tabular numerals on times, dates, scores, counters and numeric cells
  - canonical radius scale (no ad-hoc 4/5/7/9/14/16/999/99px on visible main)
  - no redundant side borders on full-bleed bars or nested cards
  - truncation / line-clamp primitives applied
  - no horizontal overflow, mobile hamburger visible at <=1024px
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 768, 1024, 1440]
PAGES = [
    "pages/student/student.html",
    "pages/student/student-calendar.html",
    "pages/student/student-assignments.html",
    "pages/student/student-grades.html",
    "pages/student/student-profile.html",
    "pages/teacher/teacher.html",
    "pages/teacher/teacher-roster.html",
    "pages/teacher/teacher-reports.html",
    "pages/admin/admin.html",
    "pages/admin/admin-users.html",
    "pages/principal/principal.html",
    "pages/shared/departments.html?portal=student",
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
                "() => [...document.styleSheets].some(s => s.href && s.href.includes('global-layout-system.css'))",
                timeout=8000,
            )
            pg.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
            pg.wait_for_function(
                "() => { const m = document.querySelector('.main'); return m && getComputedStyle(m).transform === 'none'; }",
                timeout=5000,
            )
        except Exception:
            pass
        pg.wait_for_timeout(500)
        return
    raise RuntimeError("429 repeatedly for " + rel)


PROBE = r"""() => {
  const vis = e => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
  };
  const links = [...document.head.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href') || '');
  const root = getComputedStyle(document.documentElement);
  const main = document.querySelector('.main');
  const h1 = document.querySelector('.main h1');
  // Primary content root = last direct child of .main with class containing workspace/page/container/view
  const roots = main ? [...main.children].filter(e => vis(e) && /(workspace|page|container|view|shell|tp-|principal|subpage|sa-|sr-|ac-|nb-|wktt|cal-)/i.test(e.className || '')) : [];
  const contentRoot = roots[roots.length - 1] || null;
  const cr = contentRoot ? contentRoot.getBoundingClientRect().toJSON() : null;
  const cs = contentRoot ? getComputedStyle(contentRoot) : null;

  // Ad-hoc radius census on visible main elements
  const adHoc = {};
  // 24px is the approved ZIP surface radius (classwork / department / global
  // compact toolbars). Everything else stays on the canonical scale.
  const allowed = new Set(['0px', '6px', '8px', '10px', '12px', '24px', '50%', '9999px', '999px']);
  for (const e of document.querySelectorAll('main *')) {
    if (!vis(e)) continue;
    const r = getComputedStyle(e).borderRadius;
    if (r && !allowed.has(r) && !r.includes('%') && !r.includes(' ')) {
      adHoc[r] = (adHoc[r] || 0) + 1;
    }
  }

  // Tabular numerals on numeric-looking elements
  let numTotal = 0, numTabular = 0;
  const numRe = /^\s*[\d,.:/–\-]+\s*(%|px|pts?)?\s*$/i;
  for (const e of document.querySelectorAll('main td, main time, main [class*="count"], main [class*="num"], main [class*="score"], main [class*="stat-val"], main [class*="kpi-val"], main [class*="meta"]')) {
    if (!vis(e)) continue;
    const t = (e.textContent || '').trim();
    if (numRe.test(t) && t.length <= 20) {
      numTotal++;
      if (getComputedStyle(e).fontVariantNumeric.includes('tabular-nums')) numTabular++;
    }
  }

  // Full-bleed bar side borders inside cards
  let barSideBorders = 0;
  for (const bar of document.querySelectorAll('main [class*="toolbar"], main [class*="filter-bar"], main [class*="card-head"], main [class*="rows-footer"]')) {
    if (!vis(bar)) continue;
    const s = getComputedStyle(bar);
    const bl = parseFloat(s.borderLeftWidth), br = parseFloat(s.borderRightWidth);
    if (bl > 0 || br > 0) barSideBorders++;
  }

  // Truncation utility sanity
  const trunc = document.createElement('div');
  trunc.className = 'ngis-truncate';
  document.body.appendChild(trunc);
  const truncOk = getComputedStyle(trunc).textOverflow === 'ellipsis' && getComputedStyle(trunc).whiteSpace === 'nowrap';
  trunc.remove();

  return {
    vw: innerWidth,
    docScrollW: document.documentElement.scrollWidth,
    bodyScrollW: document.body.scrollWidth,
    hasLayoutCss: links.some(l => l.includes('global-layout-system.css')),
    layoutAfterFilterBar: links.findIndex(l => l.includes('global-layout-system.css')) > links.findIndex(l => l.includes('global-filter-bar.css')),
    tokenMax: root.getPropertyValue('--ngis-layout-max').trim(),
    tokenGutter: root.getPropertyValue('--ngis-gutter-x').trim(),
    tokenCard: root.getPropertyValue('--ngis-radius-card').trim(),
    tokenControl: root.getPropertyValue('--ngis-radius-control').trim(),
    tokenAction: root.getPropertyValue('--ngis-action-col').trim(),
    mainX: main ? Math.round(main.getBoundingClientRect().x) : null,
    mainW: main ? Math.round(main.getBoundingClientRect().width) : null,
    rootX: cr ? Math.round(cr.x) : null,
    rootRight: cr ? Math.round(cr.right) : null,
    rootW: cr ? Math.round(cr.width) : null,
    rootMaxW: cs ? cs.maxWidth : null,
    rootPadL: cs ? cs.paddingLeft : null,
    h1X: h1 ? Math.round(h1.getBoundingClientRect().x) : null,
    h1Right: h1 ? Math.round(h1.getBoundingClientRect().right) : null,
    adHoc,
    numTotal, numTabular,
    barSideBorders,
    truncOk,
    hamburgerVisible: [...document.querySelectorAll('[data-action="toggle-sidebar"]')].some(e => {
      const r = e.getBoundingClientRect(), s = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
    }),
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-proxy-server"])
    for rel in PAGES:
        for w in WIDTHS:
            is_mobile = w <= 430
            ctx = browser.new_context(viewport={"width": w, "height": 820}, is_mobile=is_mobile, has_touch=is_mobile)
            pg = ctx.new_page()
            tag = f"{rel.split('/')[-1].split('?')[0]}/{w}"
            try:
                wait_ready(pg, rel)
                d = pg.evaluate(PROBE)
                check(f"{tag}.css_loaded", d["hasLayoutCss"] and d["layoutAfterFilterBar"])
                check(f"{tag}.tokens", d["tokenMax"] == "1168px" and d["tokenCard"] == "12px"
                      and d["tokenControl"] == "8px" and d["tokenAction"] == "132px",
                      str((d["tokenMax"], d["tokenGutter"], d["tokenCard"], d["tokenControl"], d["tokenAction"])))
                check(f"{tag}.no_h_scroll", d["docScrollW"] <= d["vw"] + 1 and d["bodyScrollW"] <= d["vw"] + 1,
                      f"doc={d['docScrollW']} body={d['bodyScrollW']} vw={d['vw']}")
                if w >= 1024 and d["rootX"] is not None:
                    # Centered container: symmetric insets within 24px tolerance
                    # ZIP canvases use 1280px container-max (grades + departments).
                    max_canvas = 1280 if ("student-grades.html" in rel or "departments.html" in rel) else 1168
                    leftInset = d["rootX"] - (d["mainX"] or 0)
                    rightInset = (d["mainX"] or 0) + (d["mainW"] or 0) - d["rootRight"]
                    check(f"{tag}.centered_container", d["rootW"] <= max_canvas and abs(leftInset - rightInset) <= 24,
                          f"root={d['rootX']}..{d['rootRight']} main={d['mainX']}..{(d['mainX'] or 0)+(d['mainW'] or 0)}")
                if d["h1X"] is not None:
                    check(f"{tag}.h1_not_clipped", d["h1X"] >= -1 and d["h1Right"] <= d["vw"] + 1,
                          f"h1={d['h1X']}..{d['h1Right']}")
                    check(f"{tag}.h1_left_aligned", d["h1X"] <= d["vw"] * 0.25,
                          f"h1X={d['h1X']} (unexpected centering)")
                if d["numTotal"]:
                    check(f"{tag}.tabular_numerals", d["numTabular"] >= d["numTotal"] * 0.9,
                          f"{d['numTabular']}/{d['numTotal']}")
                # ZIP redesigns keep their source-of-truth surface radii:
                # classwork ZIP = 24px hero/cards, departments ZIP = 16px cards.
                if "student-assignments.html" in rel:
                    allowed_adhoc = {"24px"}
                elif "departments.html" in rel:
                    allowed_adhoc = {"16px"}
                else:
                    allowed_adhoc = set()
                ad_hoc = {k: v for k, v in d["adHoc"].items() if k not in allowed_adhoc}
                check(f"{tag}.canonical_radii", not ad_hoc, str(d["adHoc"]))
                check(f"{tag}.no_bar_side_borders", d["barSideBorders"] == 0, str(d["barSideBorders"]))
                check(f"{tag}.truncation_primitives", d["truncOk"])
                if w <= 1024:
                    check(f"{tag}.hamburger", d["hamburgerVisible"])
            except Exception as e:
                check(f"{tag}.exception", False, repr(e))
            finally:
                ctx.close()
    browser.close()

print(f"\nGlobal layout system: {PASSED} passed, {len(FAILED)} failed")
if FAILED:
    raise SystemExit(1)
