from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    c=b.new_context(viewport={"width":390,"height":844})
    c.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');
      localStorage.setItem('ngis_user', JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
    pg=c.new_page(); pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-exams.html", wait_until="domcontentloaded"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const e=[...document.querySelectorAll('.ngis-pag-text')].find(x=>x.textContent.trim()==='Next Page');
      if(!e) return 'none'; let n=e, out=[]; for(let i=0;i<4&&n;i++,n=n.parentElement){const r=n.getBoundingClientRect();const s=getComputedStyle(n);
        out.push({tag:n.tagName,cls:(n.className||'').toString(),id:n.id,x:r.x,y:r.y,w:r.width,h:r.height,display:s.display,fontSize:s.fontSize,
                  color:s.color,overflow:s.overflow,position:s.position});} return out;}"""))
    c.close();b.close()
