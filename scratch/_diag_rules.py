from playwright.sync_api import sync_playwright

JS = """
() => {
  const el = document.getElementById('studentDetailModal');
  const out = [];
  for (const sheet of Array.from(document.styleSheets)) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { out.push(['<cross-origin>', sheet.href, String(e)]); continue; }
    if (!rules) continue;
    const walk = (list) => {
      for (const r of Array.from(list)) {
        if (r.cssRules && r.media) { walk(r.cssRules); continue; }
        if (!r.selectorText) continue;
        if (!/display\\s*:\\s*none/.test(r.cssText)) continue;
        try { if (el.matches(r.selectorText)) out.push([r.selectorText, r.style.getPropertyValue('display'), r.style.getPropertyPriority('display')]); }
        catch (e) {}
      }
    };
    walk(rules);
  }
  return out;
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html", wait_until="networkidle")
    pg.wait_for_timeout(800)
    for row in pg.evaluate(JS):
        print(row)
    b.close()
