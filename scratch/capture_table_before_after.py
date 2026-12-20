import os
from playwright.sync_api import sync_playwright
OUT='scratch/table-audit'; os.makedirs(OUT,exist_ok=True)
PAGES=[('principal-classes','/pages/principal/principal-classes.html'),
       ('admin-campus','/pages/admin/admin-campus.html'),
       ('student-assignments','/pages/student/student-assignments.html'),
       ('principal-services','/pages/principal/principal-services.html'),
       ('student-grades','/pages/student/student-grades.html')]
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    for name,path in PAGES:
        for mode in ('before','after'):
            c=b.new_context(viewport={"width":1440,"height":900})
            c.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');
              localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
            c.route("**/api/auth/me",lambda r:r.fulfill(status=200,content_type="application/json",body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
            if mode=='before':
                c.route("**/ngis-rows.js*",lambda r:r.abort())
            pg=c.new_page()
            pg.goto('http://127.0.0.1:3000'+path,wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
            if mode=='before':
                pg.evaluate("""() => document.querySelectorAll('link[href*="ngis-rows.css"]').forEach(l=>l.disabled=true)""")
            # capture header region and, when present, the pager region
            pg.screenshot(path=f'{OUT}/{mode}-{name}-top.png')
            bar=pg.locator('.ngis-pagination-wrapper').first
            if bar.count():
                try: bar.scroll_into_view_if_needed(timeout=2000)
                except Exception: pass
                pg.wait_for_timeout(200)
                pg.screenshot(path=f'{OUT}/{mode}-{name}-pager.png')
            c.close()
            print(mode,name)
    b.close()
