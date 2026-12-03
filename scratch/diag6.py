from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
JS = """() => {
  const out=[];
  for (const ss of document.styleSheets) {
    let rules; try { rules = ss.cssRules; } catch(e){ continue; }
    if(!rules) continue;
    const walk=(list, media)=>{
      for (const r of list) {
        if (r.cssRules) { walk(r.cssRules, (r.conditionText||media)); continue; }
        if (!r.selectorText || !r.style) continue;
        const pb = r.style.getPropertyValue('padding-bottom');
        if (!pb) continue;
        if (!/^body\\b|^html body\\b|\\bbody\\b/.test(r.selectorText)) continue;
        try { if (!document.body.matches(r.selectorText)) continue; } catch(e){ continue; }
        out.push({sel:r.selectorText, val:pb, imp:r.style.getPropertyPriority('padding-bottom'), media, href:(ss.href||'inline').split('/').pop()});
      }
    };
    walk(rules, '');
  }
  return out;
}"""
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/admin/admin-users-students.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
    for r in pg.evaluate(JS): print(r)
    b.close()
