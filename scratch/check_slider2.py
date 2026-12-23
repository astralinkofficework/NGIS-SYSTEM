from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url else r.continue_())
    for name,tabs in [("teacher-submissions","#submissionTabs"),("teacher-reports","#reportTabs")]:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(600)
        print(name, pg.evaluate("""(t)=>{const c=document.querySelector(t);const s=c.querySelector('.ngis-seg-slider');
          const all=[...document.querySelectorAll('.ngis-seg-slider')].map(x=>x.parentElement?.id||x.parentElement?.className);
          return {inTabs:!!s, allSliders:all, hasHasSlider:c.className};}""",tabs))
    b.close()
