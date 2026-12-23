from playwright.sync_api import sync_playwright
PAGES=["teacher-roster.html","teacher-submissions.html","teacher-lessons.html","teacher-reports.html","teacher-exams.html","teacher-incident-reports.html"]
with sync_playwright() as p:
    b=p.chromium.launch()
    for f in PAGES:
        pg=b.new_page(viewport={"width":1432,"height":900})
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        info=pg.evaluate("""() => {
          const bars=[...document.querySelectorAll('[class*="filter-bar"],[class*="filter-wrap"],[class*="toolbar"]')].filter(e=>e.getClientRects().length && e.offsetHeight>20 && e.offsetHeight<120);
          return bars.slice(0,3).map(b=>({cls:b.className,h:Math.round(b.getBoundingClientRect().height),
            ctrls:[...b.querySelectorAll('select,input[type="search"],input[type="text"],.ngis-dd-trigger,.ui-select-trigger')].map(c=>{const s=getComputedStyle(c);return {tag:c.tagName,cls:c.className,visible:!!c.getClientRects().length,bg:s.backgroundColor,border:s.border,r:s.borderRadius,h:s.height}})}));
        }""")
        print("====",f)
        for bar in info:
            print("  BAR",bar["cls"],"h",bar["h"])
            for c in bar["ctrls"][:8]: print("    ",c)
        pg.close()
    b.close()
