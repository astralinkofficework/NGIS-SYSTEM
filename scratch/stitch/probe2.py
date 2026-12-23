from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print("=== CSS ORDER ===")
    print(pg.evaluate("""() => [...document.querySelectorAll('link[rel=stylesheet]')].map((l,i)=>i+':'+l.getAttribute('href')).join('\\n')"""))
    print("=== BADGE STYLE ===")
    print(pg.evaluate("""() => { const e=document.querySelector('.status-badge'); const s=getComputedStyle(e); return {bg:s.backgroundColor,color:s.color,cls:e.className,ruleCount:document.styleSheets.length}; }"""))
    print("=== SIDEBAR ACTIVE STYLE ===")
    print(pg.evaluate("""() => { const e=document.querySelector('#sidebar .nav-link.active'); const s=getComputedStyle(e); return {bg:s.backgroundColor,color:s.color}; }"""))
    b.close()
