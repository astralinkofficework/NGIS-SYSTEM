from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {
      const e=document.querySelector('.ngis-search');
      return {html:e.outerHTML.slice(0,600), bg:getComputedStyle(e).backgroundColor, border:getComputedStyle(e).border, h:getComputedStyle(e).height,
        children:[...e.children].map(c=>({cls:c.className,bg:getComputedStyle(c).backgroundColor,border:getComputedStyle(c).border}))};
    }"""))
    print("=== search rules ===")
    print(pg.evaluate("""() => {
      const out=[];
      for(const sh of document.styleSheets){try{for(const r of sh.cssRules){
        if(r.selectorText && r.style && (r.style.getPropertyPriority('background-color')==='important'||r.style.getPropertyPriority('background')==='important') && document.querySelector('.ngis-search').matches(r.selectorText)){
          out.push((sh.href||'inline').split('/').pop()+' :: '+r.selectorText.slice(0,130)+' {bg:'+r.style.getPropertyValue('background-color')+';bgsh:'+r.style.getPropertyValue('background')+'}');
        }
      }}catch(err){}}
      return out.join('\\n');
    }"""))
    b.close()
