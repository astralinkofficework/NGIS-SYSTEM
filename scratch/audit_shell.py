from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-submissions","teacher.html","teacher-roster","teacher-reports","teacher-lessons","teacher-calendar","teacher-notifications","teacher-incident-reports","teacher-exams","teacher-profile","teacher-timetable"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    for name in PAGES:
        path=name+".html" if name.endswith(".html") else name+".html"
        pg.goto(BASE+"/pages/teacher/"+path, wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        info=pg.evaluate("""(()=>{
          const hdrs=[...document.querySelectorAll('header, .hero-topbar, .ngis-navbar, .topbar, [class*=topbar]')].filter(e=>{
            const c=getComputedStyle(e);return c.display!=='none' && e.getBoundingClientRect().height>10;
          }).map(e=>({tag:e.tagName,cls:String(e.className).slice(0,50),h:Math.round(e.getBoundingClientRect().height),y:Math.round(e.getBoundingClientRect().top)}));
          const sb=[...document.querySelectorAll('#sidebar, .sidebar, aside')].filter(e=>getComputedStyle(e).display!=='none').map(e=>({cls:String(e.className).slice(0,40),w:Math.round(e.getBoundingClientRect().width)}));
          const sbw=document.querySelector('#sidebar');
          const navItems=sbw?[...sbw.querySelectorAll('.nav-link')].slice(0,3).map(e=>{const c=getComputedStyle(e);return {h:Math.round(e.getBoundingClientRect().height),mb:c.marginBottom,pl:c.paddingLeft,pr:c.paddingRight}}):[];
          const k=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&e.textContent.trim()==='K'&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().width<40).map(e=>({cls:String(e.className),tag:e.tagName}));
          const findPage=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&(e.textContent||'').includes('Find a page')&&e.getBoundingClientRect().height>0).map(e=>({cls:String(e.className).slice(0,40)}));
          return {hdrs,sb,navItems,k,findPage,ov:document.documentElement.scrollWidth-document.documentElement.clientWidth};
        })()""")
        import json
        print("===",name,"===")
        print("  headers:",info["hdrs"])
        print("  sidebars:",info["sb"])
        print("  navItems:",info["navItems"])
        print("  strayK:",info["k"],"findPage:",info["findPage"],"ov:",info["ov"])
    b.close()
