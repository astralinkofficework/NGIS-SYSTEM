from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True); c=b.new_context(viewport={"width":1440,"height":900})
    c.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');
      localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
    c.route("**/api/auth/me",lambda r:r.fulfill(status=200,content_type="application/json",body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto("http://127.0.0.1:3000/pages/principal/principal-classes.html",wait_until="domcontentloaded"); pg.wait_for_timeout(1600)
    def st(): return pg.evaluate("""() => {const t=document.querySelector('[data-ngis-row-limit]');
      return {rows:document.querySelectorAll('#classesTableBody tr:not(.ngis-rows-empty)').length,
        total:t.getAttribute('data-ngis-rows-total'),page:t.getAttribute('data-ngis-rows-page'),range:t.getAttribute('data-ngis-rows-range'),
        summary:document.querySelector('.ngis-pagination-summary')?.textContent};}""")
    pg.locator('.ngis-rows-size').select_option('5'); pg.wait_for_timeout(250); print('size5',st())
    pg.locator('.ngis-pag-next').click(); pg.wait_for_timeout(200); pg.locator('.ngis-pag-next').click(); pg.wait_for_timeout(200); print('page3',st())
    pg.locator('#classSearchInput').fill('Grade 12'); pg.wait_for_timeout(700); print('filter later-page',st())
    pg.locator('#classSearchInput').fill('zzzz'); pg.wait_for_timeout(700); print('empty',st(), 'emptyRow',pg.locator('.ngis-rows-empty').count())
    print('errors',errs[:5]); c.close();b.close()
