import time, json
from playwright.sync_api import sync_playwright
STUDENT = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "role": "student",
           "portal": "student", "email": "student@ngis.edu.kh", "title": "Student · Grade 11-A", "avatar": ""}
INIT = """try{localStorage.setItem('ngis_token','mock-jwt-token-student');localStorage.setItem('ngis_user',%s);localStorage.setItem('ngis_active_portal','student');document.cookie='ngis_actor=student@ngis.edu.kh; path=/; max-age=604800; SameSite=Lax';}catch(e){}""" % json.dumps(json.dumps(STUDENT))
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    c = b.new_context(viewport={"width":1440,"height":900}); c.add_init_script(INIT)
    pg = c.new_page()
    for i in range(4):
        try:
            pg.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="domcontentloaded", timeout=20000); break
        except Exception: time.sleep(2)
    pg.wait_for_timeout(2500)
    print(json.dumps(pg.evaluate("""() => {
      const q=s=>document.querySelector(s);
      const st=e=>e?getComputedStyle(e):null;
      const hero=q('.workspace-hero');
      const nav=q('.workspace-quick-nav');
      const nc=q('.workspace-nav-card');
      const card=q('.workspace-card');
      const links=[...document.head.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')||'');
      return {
        hasStitch: links.some(l=>l.includes('student-stitch')),
        tail: links.slice(-8),
        heroBg: hero? st(hero).backgroundImage.slice(0,80)+' | '+st(hero).backgroundColor : null,
        heroRadius: hero? st(hero).borderRadius : null,
        heroPad: hero? st(hero).padding : null,
        navDisplay: nav? st(nav).display+' / '+st(nav).gridTemplateColumns : null,
        navCardBg: nc? st(nc).backgroundColor : null,
        navCardBorder: nc? st(nc).border : null,
        navCardRadius: nc? st(nc).borderRadius : null,
        cardRadius: card? st(card).borderRadius : null,
        cardBorder: card? st(card).border : null,
        cardBg: card? st(card).backgroundColor : null,
        shellMax: q('.workspace-shell')? st(q('.workspace-shell')).maxWidth+' pad '+st(q('.workspace-shell')).padding : null,
      };
    }"""), indent=1))
    b.close()
