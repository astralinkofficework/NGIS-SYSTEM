from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in (320,390,768):
        ctx=b.new_context(viewport={'width':w,'height':844}); pg=ctx.new_page()
        pg.goto(BASE+'/pages/principal/principal-calendar.html', wait_until='networkidle'); pg.wait_for_timeout(1400)
        print(w,'h-overflow',pg.evaluate("()=>document.documentElement.scrollWidth-innerWidth"))
        ctx.close()
    b.close()
