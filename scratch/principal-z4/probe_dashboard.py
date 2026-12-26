import json
from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
USER={"id":"PRN-2024-001","firstName":"Dr. Ly","lastName":"Bunheng","email":"principal@ngis.edu.kh","role":"principal","portal":"principal","title":"Campus Principal"}
OUT="scratch/principal-z4"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"]); ctx=b.new_context(viewport={"width":1440,"height":1000}); pg=ctx.new_page()
    errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type=="error" else None)
    pg.add_init_script("localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg.goto(BASE+"/pages/principal/principal.html", wait_until="domcontentloaded")
    pg.wait_for_selector(".pe-hero", timeout=10000); pg.wait_for_timeout(1800)
    def m():
        return pg.evaluate("""() => {
          const q=s=>document.querySelector(s); const r=e=>e?e.getBoundingClientRect().toJSON():null; const cs=e=>e?getComputedStyle(e):null;
          return {
            vw: innerWidth, docW: document.documentElement.scrollWidth, ov: document.documentElement.scrollWidth - innerWidth,
            h1: q('.pe-h1') ? cs(q('.pe-h1')).fontFamily.split(',')[0]+' '+cs(q('.pe-h1')).fontSize+'/'+cs(q('.pe-h1')).lineHeight+' w'+cs(q('.pe-h1')).fontWeight : null,
            canvas: q('.pe-canvas') ? {w: Math.round(r(q('.pe-canvas')).width), pad: cs(q('.pe-canvas')).padding, maxW: cs(q('.pe-canvas')).maxWidth} : null,
            hero: q('.pe-hero') ? {w: Math.round(r(q('.pe-hero')).width), h: Math.round(r(q('.pe-hero')).height), pad: cs(q('.pe-hero')).padding, bg: cs(q('.pe-hero')).backgroundColor, radius: cs(q('.pe-hero')).borderRadius} : null,
            btn: q('#peReviewApprovals') ? {w: Math.round(r(q('#peReviewApprovals')).width), h: Math.round(r(q('#peReviewApprovals')).height), fs: cs(q('#peReviewApprovals')).fontSize, bg: cs(q('#peReviewApprovals')).backgroundColor, color: cs(q('#peReviewApprovals')).color} : null,
            kpis: [...document.querySelectorAll('.pe-kpi')].map(e=>({w: Math.round(r(e).width), h: Math.round(r(e).height), val: e.querySelector('.pe-kpi-value').innerText, fs: cs(e.querySelector('.pe-kpi-value')).fontSize, note: e.querySelector('.pe-kpi-note').innerText})),
            quick: [...document.querySelectorAll('.pe-quick-item')].map(e=>({w: Math.round(r(e).width), h: Math.round(r(e).height), bg: cs(e).backgroundColor, fs: cs(e).fontSize})),
            split: q('.pe-split') ? {cols: cs(q('.pe-split')).gridTemplateColumns} : null,
            attn: [...document.querySelectorAll('.pe-attn-item')].map(e=>({t: e.querySelector('.pe-attn-title').innerText.slice(0,40), sub: e.querySelector('.pe-attn-sub').innerText, act: (e.querySelector('.pe-attn-actions').innerText||'').trim(), bg: cs(e).backgroundColor})),
            attnBtn: q('.pe-attn-actions .pe-btn') ? {fs: cs(q('.pe-attn-actions .pe-btn')).fontSize, pad: cs(q('.pe-attn-actions .pe-btn')).padding, bg: cs(q('.pe-attn-actions .pe-btn')).backgroundColor} : null,
            sched: [...document.querySelectorAll('.pe-sched-row')].map(e=>({t: e.querySelector('.pe-sched-title').innerText, time: e.querySelector('.pe-sched-time').innerText, font: cs(e.querySelector('.pe-sched-time')).fontFamily.split(',')[0]})),
            counts: {students: q('#statStudents')?.innerText, teachers: q('#statTeachers')?.innerText, approvals: q('#statApprovals')?.innerText, btn: q('#statApprovalsBtn')?.innerText, viewAll: q('#dtApprovalsCount')?.innerText, note: q('#statApprovalsNote')?.innerText},
            greet: q('#peDashGreeting')?.innerText, date: q('#peDashDate')?.innerText,
            topbar: !!q('#heroBanner') && q('#heroBanner').tagName + '.' + (q('#heroBanner').className||''),
            heroBody: !!q('.hero-body')
          };
        }""")
    for name,w in [("desktop",1440),("tablet",768),("mobile",390),("small",320)]:
        pg.set_viewport_size({"width":w,"height":1000}); pg.wait_for_timeout(600)
        pg.screenshot(path=f"{OUT}/dash-{name}.png", full_page=True)
        print("==",name,"=="); print(json.dumps(m(), indent=1))
    print("ERRORS:", errs[:5])
    ctx.close(); b.close()
