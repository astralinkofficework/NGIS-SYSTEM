from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(1200)
    print(pg.evaluate("""() => {
      const e=document.querySelector('.roster-filter-bar .ngis-dd-trigger');
      const s=getComputedStyle(e);
      return {cls:e.className,bg:s.backgroundColor,border:s.border,radius:s.borderRadius,h:s.height,minH:s.minHeight,pad:s.padding};
    }"""))
    print("=== winning rules ===")
    print(pg.evaluate("""() => {
      const e=document.querySelector('.roster-filter-bar .ngis-dd-trigger');
      const out=[];
      for(const sh of document.styleSheets){try{for(const r of sh.cssRules){
        if(r.selectorText && r.style && (r.style.getPropertyPriority('background-color')==='important'||r.style.getPropertyPriority('border')==='important'||r.style.getPropertyPriority('background')==='important') && e.matches(r.selectorText)){
          out.push((sh.href||'inline').split('/').pop()+' :: '+r.selectorText.slice(0,150)+' {bg:'+r.style.getPropertyValue('background-color')+';bgsh:'+r.style.getPropertyValue('background')+';border:'+r.style.getPropertyValue('border')+'}');
        }
      }}catch(err){}}
      return out.join('\\n');
    }"""))
    b.close()
