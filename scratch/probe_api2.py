from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(); pg=ctx.new_page()
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
    print(pg.evaluate("""async ()=>{
      const t=(window.getToken&&window.getToken())||localStorage.getItem('ngis_token')||'';
      const r=await fetch('/api/teacher/classes/cls-10a/submissions',{headers:{Authorization:'Bearer '+t}});
      const j=await r.json();
      const subs=j.data||[];
      const byStudent={};
      subs.forEach(s=>{byStudent[s.studentId]=(byStudent[s.studentId]||0)+1;});
      return {status:r.status,total:subs.length,statuses:[...new Set(subs.map(s=>s.status))],keys:subs[0]?Object.keys(subs[0]):[],byStudentSample:Object.entries(byStudent).slice(0,3)};
    }"""))
    print(pg.evaluate("""async ()=>{
      const t=(window.getToken&&window.getToken())||localStorage.getItem('ngis_token')||'';
      const r=await fetch('/api/students/2026-STD-0142',{headers:{Authorization:'Bearer '+t}});
      const j=await r.json(); return j;
    }"""))
    b.close()
