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
            pg.goto("http://127.0.0.1:3000/pages/shared/departments.html?portal=student", wait_until="domcontentloaded", timeout=20000); break
        except Exception: time.sleep(2)
    pg.wait_for_timeout(3000)
    print(json.dumps(pg.evaluate("""() => {
      const m=document.querySelector('.main');
      const t=document.querySelector('.dept-title, .ac-page-title, h1');
      const out={mainClass:m.className, mainOpacity:getComputedStyle(m).opacity, bodyClass:document.body.className};
      if(t){let e=t, chain=[]; while(e && e!==document.body){ const s=getComputedStyle(e); if(s.opacity!=='1'||s.filter!=='none'||s.transform!=='none') chain.push({tag:e.tagName,cls:(e.className||'').toString().slice(0,50),op:s.opacity,flt:s.filter,tf:s.transform}); e=e.parentElement;} out.chain=chain; out.titleOpacity=t?getComputedStyle(t).opacity:null; out.titleColor=t?getComputedStyle(t).color:null;}
      return out;
    }"""), indent=1))
    b.close()
