from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:3000/pages/student/student.html"

JS = r"""() => {
  const out = {};
  const props = ['position', 'top', 'bottom', 'left', 'right', 'height', 'min-height', 'max-height', 'flex', 'margin', 'padding', 'transform', 'width', 'box-sizing', 'overflow-y', 'inset'];
  const targets = [['#sidebar', () => document.querySelector('#sidebar')],
                   ['.side-brand', () => document.querySelector('#sidebar > .side-brand')],
                   ['.side-nav', () => document.querySelector('#sidebar > .side-nav')],
                   ['.side-foot', () => document.querySelector('#sidebar > .side-foot')]];
  for (const [sel, get] of targets) {
    const el = get();
    if (!el) { out[sel] = 'NO EL'; continue; }
    const hits = [];
    for (const sheet of document.styleSheets) {
      let rules;
      try { rules = sheet.cssRules; } catch(e) { continue; }
      const href = (sheet.href || 'inline').split('/').pop();
      const walk = (list, media) => {
        for (const r of list) {
          if (r.type === CSSRule.MEDIA_RULE || r.type === CSSRule.SUPPORTS_RULE) {
            walk(r.cssRules, media + (r.conditionText ? ' @' + r.conditionText : ''));
            continue;
          }
          if (r.type !== CSSRule.STYLE_RULE) continue;
          let matched = false;
          try { matched = el.matches(r.selectorText); } catch(e) {}
          if (!matched) continue;
          const decls = {};
          for (const p of props) {
            const v = r.style.getPropertyValue(p);
            if (v) decls[p] = v + (r.style.getPropertyPriority(p) === 'important' ? ' !important' : '');
          }
          if (Object.keys(decls).length) hits.push({href, media, selector: r.selectorText, decls});
        }
      };
      walk(rules, '');
    }
    out[sel] = hits;
  }
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 375, "height": 780}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(400)
    page.evaluate("() => document.querySelector('[data-action=\"toggle-sidebar\"]')?.click()")
    page.wait_for_timeout(300)
    res = page.evaluate(JS)
    for sel, hits in res.items():
        print(f"=== {sel} ===")
        if isinstance(hits, str): print(" ", hits); continue
        for h in hits:
            print(f"  [{h['href']}]{h['media']} | {h['selector']}")
            for k, v in h['decls'].items():
                print(f"      {k}: {v}")
    b.close()
