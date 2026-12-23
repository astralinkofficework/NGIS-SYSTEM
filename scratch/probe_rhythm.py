from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-submissions","teacher-roster","teacher-reports","teacher-lessons","teacher-calendar","teacher-notifications","teacher-exams","teacher-incident-reports"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    for name in PAGES:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        d=pg.evaluate("""(()=>{
          const R=s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);
            return {y:Math.round(r.top),b:Math.round(r.bottom),x:Math.round(r.left),w:Math.round(r.width),mt:c.marginTop,mb:c.marginBottom,pad:c.padding,gap:c.gap};};
          const wrap=document.querySelector('.tp-workspace, .main > .page');
          const kids=[...(wrap?wrap.children:[])].filter(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&r.height>2;}).slice(0,8);
          return {
            wrapPad: wrap?getComputedStyle(wrap).padding:null,
            kids: kids.map(e=>({cls:String(e.className).slice(0,34),y:Math.round(e.getBoundingClientRect().top),b:Math.round(e.getBoundingClientRect().bottom),mt:getComputedStyle(e).marginTop,mb:getComputedStyle(e).marginBottom}))
          };
        })()""")
        print("===",name,"wrapPad",d["wrapPad"])
        prev=None
        for k in d["kids"]:
            gap = (k["y"]-prev["b"]) if prev else None
            print(f"   {k['cls']:<36} y={k['y']:>4} h={k['b']-k['y']:>4} mt={k['mt']:<6} mb={k['mb']:<6} gapPrev={gap}")
            prev=k
    b.close()
