from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    sels=[".tp-table-card",".tp-kpi-card",".status-badge",".tp-filter-bar select", "#submissionTabs > [role=tab]",".htb-ctrl-btn",".htb-search-wrap"]
    def snap():
        return pg.evaluate("""(sels)=>sels.map(s=>{const e=document.querySelector(s);if(!e)return [s,'MISSING'];const c=getComputedStyle(e);
          return [s,{bg:c.backgroundColor,bd:c.border,r:c.borderRadius}];})""", sels)
    with_flat=snap()
    pg.evaluate("""(()=>{[...document.head.querySelectorAll('link')].filter(l=>(l.getAttribute('href')||'').includes('flat-surfaces.css')).forEach(l=>l.remove());})()""")
    pg.wait_for_timeout(150)
    without_flat=snap()
    for (s,a),(_,b_) in zip(with_flat,without_flat):
        changed = a!=b_
        print(f"{s:38s} {'CHANGED' if changed else 'same   '} | flat:{a} | legacy:{b_}")
    b.close()
