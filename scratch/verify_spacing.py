from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-submissions","teacher-roster","teacher-reports","teacher-lessons",
       "teacher-calendar","teacher-notifications","teacher-exams","teacher-incident-reports",
       "teacher-profile","teacher-timetable","teacher-student-profile","teacher.html"]
PAGES=["teacher-"+x if not x.startswith("teacher") else x for x in PAGES]
PAGES=["teacher.html" if x=="teacher-teacher.html" else x for x in PAGES]
PAGES=[x+".html" if not x.endswith(".html") else x for x in PAGES]
# normalize
PAGES=["teacher.html" if x=="teacher-teacher.html" else x for x in PAGES]
PAGES=sorted(set(PAGES))
URLS=["pages/teacher/"+p for p in PAGES]+["pages/shared/announcements.html?portal=teacher"]
fails=[]; checks=0
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    for w in (1280,1440):
        pg=b.new_page(viewport={"width":w,"height":900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        for u in URLS:
            pg.goto(BASE+"/"+u, wait_until="domcontentloaded")
            pg.wait_for_timeout(1200)
            d=pg.evaluate("""(()=>{
              const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
              const brands=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')&&vis(e)).length;
              const findPage=[...document.querySelectorAll('input,button,div')].filter(e=>(e.placeholder||e.textContent||'').includes('Find a page')&&vis(e)).length;
              // Exclude legitimate Khmer Literature subject-code badges (#FED766)
              const kbtn=[...document.querySelectorAll('button,a,span')].filter(e=>e.textContent.trim()==='K'&&vis(e)&&!(e.getAttribute('style')||'').includes('FED766')).length;
              const navs=document.querySelectorAll('#sidebar .nav-link').length;
              const sb=document.querySelector('#sidebar');
              const sbW=sb?Math.round(sb.getBoundingClientRect().width):0;
              const nav=document.querySelector('#sidebar .side-nav');
              const navFit=nav?(nav.scrollHeight<=nav.clientHeight+2):true;
              const clipped=[...document.querySelectorAll('#sidebar .nav-link-label')].filter(e=>e.scrollWidth>e.clientWidth+1).length;
              const overflow=document.documentElement.scrollWidth>window.innerWidth+1;
              const negMarg=[...document.querySelectorAll('#sidebar, .sidebar, .ngis-navbar, .hero-topbar, main, .main-content, [class*=workspace]')].filter(e=>vis(e)).map(e=>{const c=getComputedStyle(e);return [c.marginLeft,c.marginTop];}).filter(x=>x[0].startsWith('-')||x[1].startsWith('-')).length;
              const navbar=document.querySelector('.ngis-navbar');
              const main=document.querySelector('.main');
              const navOff=navbar?Math.round(navbar.getBoundingClientRect().left):-1;
              const mainOff=main?Math.round(main.getBoundingClientRect().left)-16:-1; // .main has 16px left pad
              return {brands,findPage,kbtn,navs,sbW,navFit,clipped,overflow,negMarg,navOff,mainOff};
            })()""")
            checks+=1
            tag=f"[{w}] {u}"
            if d["brands"]!=1: fails.append(f"{tag}: brands={d['brands']} (expected 1)")
            if d["findPage"]!=0: fails.append(f"{tag}: Find a page={d['findPage']}")
            if d["kbtn"]!=0: fails.append(f"{tag}: stray K={d['kbtn']}")
            if d["navs"]!=13: fails.append(f"{tag}: navs={d['navs']}")
            if d["sbW"]!=240: fails.append(f"{tag}: sidebarW={d['sbW']}")
            if not d["navFit"]: fails.append(f"{tag}: sidebar nav overflows (scroll)")
            if d["clipped"]!=0: fails.append(f"{tag}: clipped nav labels={d['clipped']}")
            if d["overflow"]: fails.append(f"{tag}: horizontal overflow")
            if d["negMarg"]!=0: fails.append(f"{tag}: negative margins={d['negMarg']}")
            if d["navOff"]!=240: fails.append(f"{tag}: navbar offset={d['navOff']}")
            if errs: fails.append(f"{tag}: JS errors={errs[:2]}")
        pg.close()
    b.close()
print(f"CHECKS: {checks}  FAILURES: {len(fails)}")
for f in fails: print("  FAIL", f)
