from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(); pg=ctx.new_page()
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(1500)
    print('token?', pg.evaluate("()=>!!(localStorage.getItem('ngis_token')||localStorage.getItem('ngis_auth_token'))"))
    print(pg.evaluate("""async ()=>{
      const t=(window.getToken&&window.getToken())||localStorage.getItem('ngis_token')||localStorage.getItem('ngis_auth_token')||'';
      const r=await fetch('/api/teacher/classes',{headers:{Authorization:'Bearer '+t}});
      const j=await r.json();
      return {status:r.status, sample:(j.data||[]).slice(0,3)};
    }"""))
    print(pg.evaluate("""async ()=>{
      const t=(window.getToken&&window.getToken())||localStorage.getItem('ngis_token')||localStorage.getItem('ngis_auth_token')||'';
      const r=await fetch('/api/teacher/classes/a/submissions',{headers:{Authorization:'Bearer '+t}});
      const j=await r.json();
      return {status:r.status, total:(j.meta||{}).total, sample:(j.data||[]).slice(0,2)};
    }"""))
    b.close()
