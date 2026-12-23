from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {
      const out={};
      for (const sel of ['.roster-filter-bar','.ngis-search','.roster-select-wrap','#rosterClassFilter','.roster-filter-select','.roster-reset-btn']) {
        const e=document.querySelector(sel); if(!e){out[sel]='none';continue;}
        const s=getComputedStyle(e);
        out[sel]={bg:s.backgroundColor,border:s.border,radius:s.borderRadius,h:s.height,pad:s.padding,disp:s.display};
      }
      return out;
    }"""))
    print("=== RULES setting background-color/border on #rosterClassFilter wrapper ===")
    print(pg.evaluate("""() => {
      const e=document.querySelector('.roster-select-wrap');
      const out=[];
      for (const sh of document.styleSheets){try{for(const r of sh.cssRules){
        if(r.selectorText && r.style && (r.style.getPropertyPriority('background-color')==='important'||r.style.getPropertyPriority('border')==='important') && e.matches(r.selectorText)){
          out.push((sh.href||'inline').split('/').pop()+' :: '+r.selectorText.slice(0,150)+' {bg:'+r.style.getPropertyValue('background-color')+';border:'+r.style.getPropertyValue('border')+'}');
        }
      }}catch(err){}}
      return out.join('\\n');
    }"""))
    b.close()
