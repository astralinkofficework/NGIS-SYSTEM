from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(900)
    pg.mouse.move(700,450); pg.mouse.wheel(0,300); pg.wait_for_timeout(300)
    print('baseline wheel ->', pg.evaluate('window.scrollY'))
    pg.evaluate("window.scrollTo(0,0)")
    pg.add_style_tag(content=".table-responsive,.ngis-table-wrap,.exw-table-wrap,.scroll-container{overscroll-behavior:auto !important;}")
    pg.wait_for_timeout(200)
    pg.mouse.move(700,450); pg.mouse.wheel(0,300); pg.wait_for_timeout(300)
    print('after overscroll auto ->', pg.evaluate('window.scrollY'))
    b.close()
