from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    for name,tabs in [("teacher-submissions","#submissionTabs"),("teacher-reports","#reportTabs")]:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(1200)
        print(name, pg.evaluate("""(t)=>{const c=document.querySelector(t),a=c.querySelector('[role=tab].active');
          const s=c.querySelector('.ngis-seg-slider');
          return {actBg:getComputedStyle(a).backgroundColor,actColor:getComputedStyle(a).color,
            hasSlider:!!s,sliderDisplay:s?getComputedStyle(s).display:null,
            cBg:getComputedStyle(c).backgroundColor,cBorder:getComputedStyle(c).border,cR:getComputedStyle(c).borderRadius};}""",tabs))
    b.close()
