import json
from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:3000'
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); p=ctx.new_page()
    p.goto(BASE+'/pages/teacher/teacher-incident-reports.html?x=1', wait_until='networkidle')
    p.wait_for_selector('.inc-card')
    p.click('#btnCreateIncidentReport'); p.wait_for_timeout(500)
    out=p.evaluate('''() => {
      const o=document.getElementById('incCreateModal'); const c=o.querySelector('.inc-modal-card');
      const hits=[];
      for (const sh of document.styleSheets) { let rs; try{rs=sh.cssRules}catch(e){continue}
        const walk=(list,media)=>{for(const r of list){ if(r.cssRules && !r.selectorText){walk(r.cssRules, r.conditionText||media); continue;} if(!r.selectorText) continue;
          let m=false; try{m=c.matches(r.selectorText)||o.matches(r.selectorText)}catch(e){}
          if(m && r.style && /padding|border-radius|max-width/.test(r.style.cssText.replace(/--[a-z-]+[^;]*;/g,''))) hits.push((sh.href||'inline').split('/').pop()+' | '+(media||'')+' | '+r.selectorText.slice(0,90)+' | '+r.style.cssText.slice(0,110));
        }}; walk(rs,''); }
      const cs=getComputedStyle(o), cc=getComputedStyle(c);
      return JSON.stringify({ovPad:cs.padding, ovDisp:cs.display, cardRadius:cc.borderRadius, cardMaxW:cc.maxWidth, cardW:c.getBoundingClientRect().width, mq640:matchMedia('(max-width: 640px)').matches, innerW:innerWidth, hits},null,1);
    }''')
    print(out); ctx.close(); b.close()