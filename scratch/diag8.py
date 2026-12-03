from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in (390,768,1440):
        ctx=b.new_context(viewport={'width':w,'height':844}); pg=ctx.new_page()
        pg.goto(BASE+'/pages/admin/admin-users-students.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
        print(w,'body padding-bottom',pg.evaluate("()=>getComputedStyle(document.body).paddingBottom"))
        ctx.close()
    b.close()
