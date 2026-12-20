from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    for name,path,sel in [('principal-classes','/pages/principal/principal-classes.html',"[data-purpose='table-pagination']"),
                          ('admin-campus','/pages/admin/admin-campus.html',"[data-purpose='table-pagination-footer']"),
                          ('principal-services','/pages/principal/principal-services.html','#paginationNav')]:
        c=b.new_context(viewport={"width":1440,"height":900})
        c.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');
          localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
        c.route("**/api/auth/me",lambda r:r.fulfill(status=200,content_type="application/json",body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
        c.route("**/ngis-rows.js*",lambda r:r.abort())
        pg=c.new_page(); pg.goto('http://127.0.0.1:3000'+path,wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
        pg.evaluate("""() => document.querySelectorAll('link[href*="ngis-rows.css"]').forEach(l=>l.disabled=true)""")
        loc=pg.locator(sel).first
        if loc.count():
            try: loc.scroll_into_view_if_needed(timeout=2000)
            except Exception: pass
        pg.wait_for_timeout(200)
        pg.screenshot(path=f'scratch/table-audit/before-{name}-pager.png'); c.close()
    b.close()
