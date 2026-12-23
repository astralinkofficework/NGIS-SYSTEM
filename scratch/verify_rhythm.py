from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-submissions","teacher-roster","teacher-reports","teacher-lessons","teacher-calendar","teacher-notifications","teacher-exams","teacher-incident-reports"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    print("=== VERTICAL RHYTHM (gap between direct children of workspace) ===")
    for name in PAGES:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(650)
        d=pg.evaluate("""(()=>{
          const wrap=document.querySelector('.tp-workspace, .main > .page');
          const kids=[...(wrap?wrap.children:[])].filter(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&r.height>2;}).slice(0,7);
          const gaps=[]; for(let i=1;i<kids.length;i++) gaps.push(Math.round(kids[i].getBoundingClientRect().top-kids[i-1].getBoundingClientRect().bottom));
          const th=document.querySelector('.tp-table thead th');
          const td=document.querySelector('.tp-table tbody td');
          const idc=document.querySelector('.ngis-id-cell');
          return {pad:getComputedStyle(wrap).padding, gap:getComputedStyle(wrap).gap, gaps,
            thPad:th?getComputedStyle(th).padding:'-', tdPad:td?getComputedStyle(td).padding:'-',
            avatarGap:idc?getComputedStyle(idc).gap:'-'};
        })()""")
        print(f"{name:<28} pad={d['pad']:<22} gap={d['gap']:<5} gaps={d['gaps']} th={d['thPad']} td={d['tdPad']} avatar={d['avatarGap']}")
    b.close()
