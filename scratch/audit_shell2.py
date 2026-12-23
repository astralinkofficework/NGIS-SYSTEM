from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-submissions","teacher-roster","teacher-reports","teacher-lessons","teacher-calendar","teacher-notifications","teacher-incident-reports","teacher-exams","teacher-profile","teacher-timetable","teacher-gradebook","teacher-departments","teacher-documents","teacher-student-profile","teacher-announcements"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    for name in PAGES:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(600)
        info=pg.evaluate("""(()=>{
          const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
          const brands=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')&&vis(e)).map(e=>({cls:String(e.className).slice(0,30),tag:e.tagName}));
          const findPage=[...document.querySelectorAll('input,button,div')].filter(e=>(e.placeholder||e.textContent||'').includes('Find a page')&&vis(e)).map(e=>({cls:String(e.className).slice(0,40),tag:e.tagName}));
          const kbtn=[...document.querySelectorAll('button,a,span')].filter(e=>e.textContent.trim()==='K'&&vis(e)).map(e=>({cls:String(e.className).slice(0,40),tag:e.tagName}));
          const negMarg=[...document.querySelectorAll('#sidebar, .sidebar, .ngis-navbar, .hero-topbar, main, .main-content, [class*=workspace]')].filter(e=>vis(e)).map(e=>{const c=getComputedStyle(e);return [e.id||String(e.className).slice(0,30),c.marginLeft,c.marginTop];}).filter(x=>x[1].startsWith('-')||x[2].startsWith('-'));
          const navs=document.querySelectorAll('#sidebar .nav-link').length;
          return {brands,findPage,kbtn,negMarg,navs,url:location.pathname.split('/').pop()};
        })()""")
        print("===",name,"===","brands:",len(info["brands"]),"findPage:",len(info["findPage"]),"K:",len(info["kbtn"]),"navs:",info["navs"],"negMarg:",info["negMarg"])
        if info["findPage"] or info["kbtn"] or len(info["brands"])>1: print("   DETAIL",info)
    b.close()
