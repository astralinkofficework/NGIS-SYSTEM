from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    for name,bar in [("teacher-roster",".roster-filter-bar"),("teacher-submissions",".tp-filter-bar"),("teacher-lessons",".tp-filter-bar"),("teacher-reports",".reports-filter-bar")]:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(600)
        print("===",name,"===")
        info=pg.evaluate("""(bar)=>{
          const el=document.querySelector(bar); if(!el)return 'NO BAR';
          return [...el.querySelectorAll('*')].filter(e=>{
            const c=getComputedStyle(e); return c.display!=='none' && (e.tagName==='SELECT'||e.tagName==='INPUT'||e.tagName==='BUTTON'||e.className&&String(e.className).includes('trigger'));
          }).slice(0,20).map(e=>{const c=getComputedStyle(e);return {tag:e.tagName,cls:String(e.className).slice(0,60),id:e.id,bg:c.backgroundColor,bd:c.border,r:c.borderRadius,w:Math.round(e.getBoundingClientRect().width)}});
        }""",bar)
        for x in info: print("  ",x)
    b.close()
