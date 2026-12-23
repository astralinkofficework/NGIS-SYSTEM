from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    print(pg.evaluate("""(()=>{
      const g=s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);
        return {x:Math.round(r.left),y:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height),ml:c.marginLeft,mr:c.marginRight,mt:c.marginTop,pad:c.padding,gap:c.gap,pos:c.position};};
      return {
        navbar:g('.ngis-navbar'), navLeft:g('.ngis-nav-left'), navBrand:g('.ngis-nav-brand-wrap'),
        sidebar:g('#sidebar'), sideBrand:g('.side-brand'), sbSearch:g('.sb-search-wrap'),
        shell:g('.shell'), main:g('.shell > .main'),
        pageWrap:g('.tp-page-wrap, .page-wrap, main, .main-content, .content'),
        header:g('.tp-page-header'), kpi:g('.tp-kpi-grid, .kpi-grid'), filter:g('.tp-filter-bar'),
        tableCard:g('.tp-table-card'), tabs:g('#submissionTabs')
      };
    })()"""))
    b.close()
