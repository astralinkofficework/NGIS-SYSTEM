from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:3000'
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); p=ctx.new_page()
    p.goto(BASE+'/pages/teacher/teacher-incident-reports.html?y=2', wait_until='networkidle')
    p.wait_for_selector('.inc-card'); p.click('#btnCreateIncidentReport'); p.wait_for_timeout(400)
    print(p.evaluate('''() => { const c=document.querySelector('#incCreateModal .inc-modal-card'); const s=getComputedStyle(c);
      const out={radius:s.borderRadius, border:s.borderTopWidth, h:s.height, maxH:s.maxHeight, width:s.width};
      for (const sh of document.styleSheets) { let rs; try{rs=sh.cssRules}catch(e){continue}
        const walk=(list,media)=>{for(const r of list){ if(r.cssRules && !r.selectorText){walk(r.cssRules, r.conditionText||media);continue;} if(!r.selectorText||!r.style) continue;
          let m=false; try{m=c.matches(r.selectorText)}catch(e){}
          if(m && /border-radius/.test(r.style.cssText)) out[(sh.href||'inline').split('/').pop()+' '+(media||'')+' '+r.selectorText.slice(0,60)]=r.style.cssText.slice(0,100);
        }}; walk(rs,''); }
      return JSON.stringify(out,null,1); }'''))
    ctx.close(); b.close()