"""Diagnostic: measure page container alignment, radius/border noise, numeric formatting."""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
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

PROBE = r"""() => {
  const vis = e => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
  };
  const main = document.querySelector('.main');
  const h1 = document.querySelector('.main h1');
  // Top-level content containers inside .main
  const roots = main ? [...main.children].filter(vis).map(e => ({
    cls: (e.className || e.tagName).toString().slice(0, 60),
    x: Math.round(e.getBoundingClientRect().x),
    right: Math.round(e.getBoundingClientRect().right),
    w: Math.round(e.getBoundingClientRect().width),
    padL: getComputedStyle(e).paddingLeft,
    padR: getComputedStyle(e).paddingRight,
  })) : [];
  // Radius & border census on visible elements
  const radii = {}, borders = {}, shadows = {};
  let totalVis = 0;
  for (const e of document.querySelectorAll('main *, .main *')) {
    if (!vis(e)) continue;
    totalVis++;
    const s = getComputedStyle(e);
    const r = s.borderRadius;
    if (r && r !== '0px') radii[r] = (radii[r] || 0) + 1;
    const bw = parseFloat(s.borderTopWidth) + parseFloat(s.borderLeftWidth) + parseFloat(s.borderRightWidth) + parseFloat(s.borderBottomWidth);
    if (bw > 0) borders[Math.round(bw)] = (borders[Math.round(bw)] || 0) + 1;
    if (s.boxShadow && s.boxShadow !== 'none') shadows[s.boxShadow.slice(0, 40)] = (shadows[s.boxShadow.slice(0, 40)] || 0) + 1;
  }
  // Numeric elements without tabular nums
  let numeric = 0, numericTab = 0;
  const numRe = /^\s*[\d,.:/–\-]+\s*(%|px|pts?)?\s*$/i;
  for (const e of document.querySelectorAll('main td, main .badge, main .status, main .count, main [class*="num"], main [class*="score"], main [class*="time"], main [class*="date"], main [class*="meta"]')) {
    if (!vis(e)) continue;
    const t = (e.textContent || '').trim();
    if (numRe.test(t) && t.length <= 20) {
      numeric++;
      if (getComputedStyle(e).fontVariantNumeric.includes('tabular-nums')) numericTab++;
    }
  }
  return {
    vw: innerWidth,
    docScrollW: document.documentElement.scrollWidth,
    mainRect: main ? {x: Math.round(main.getBoundingClientRect().x), w: Math.round(main.getBoundingClientRect().width)} : null,
    h1: h1 ? {x: Math.round(h1.getBoundingClientRect().x), right: Math.round(h1.getBoundingClientRect().right), w: Math.round(h1.getBoundingClientRect().width)} : null,
    roots: roots.slice(0, 8),
    totalVis,
    topRadii: Object.entries(radii).sort((a,b)=>b[1]-a[1]).slice(0, 12),
    borders,
    shadowCount: Object.values(shadows).reduce((a,b)=>a+b,0),
    numeric, numericTab,
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    out = {}
    for w in (1440, 390):
        for rel in PAGES:
            ctx = b.new_context(viewport={"width": w, "height": 900})
            pg = ctx.new_page()
            try:
                resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
                pg.wait_for_timeout(500)
                out[f"{w}|{rel}"] = pg.evaluate(PROBE)
            except Exception as e:
                out[f"{w}|{rel}"] = {"error": repr(e)[:120]}
            ctx.close()
    b.close()

for k, v in out.items():
    if "error" in v:
        print(k, "ERROR", v["error"])
        continue
    print(f"\n=== {k} (vw={v['vw']} scrollW={v['docScrollW']} main={v['mainRect']}) ===")
    print("  h1:", v["h1"], "roots:", [(r["cls"], r["x"], r["right"]) for r in v["roots"]])
    print("  vis:", v["totalVis"], "borders:", v["borders"], "shadows:", v["shadowCount"],
          "numeric:", f"{v['numericTab']}/{v['numeric']}")
    print("  radii:", v["topRadii"][:8])
