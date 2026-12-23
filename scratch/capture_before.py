from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
targets=[
 ("announcements", "pages/shared/announcements.html?portal=teacher", 1280, 800),
 ("topbar", "pages/teacher/teacher.html", 1280, 800),
]
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,path,w,h in targets:
        pg=b.new_page(viewport={"width":w,"height":h})
        errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(BASE+"/"+path, wait_until="networkidle")
        pg.wait_for_timeout(600)
        pg.screenshot(path=f"scratch/before_{name}.png")
        # computed styles of key elements
        if name=="announcements":
            sels=[".ann-cat-tab:not(.active)",".ann-cat-tab.active",".htb-search-wrap",".htb-search-kbd",".htb-ctrl-btn",".htb-profile-chip"]
        else:
            sels=[".htb-search-wrap",".htb-search-kbd",".htb-ctrl-btn",".htb-hamburger",".htb-profile-chip"]
        for s in sels:
            el=pg.query_selector(s)
            if el:
                st=el.evaluate("e=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius,color:c.color,h:c.height}}")
                print(name,s,st)
        print(name,"errs",errs)
        pg.close()
    b.close()
