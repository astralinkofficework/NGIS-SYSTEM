from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
pages=['pages/admin/admin-assignments.html','pages/teacher/teacher-roster.html','pages/student/student-grades.html']
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    for path in pages:
        pg.goto(BASE+'/'+path, wait_until='networkidle'); pg.wait_for_timeout(900)
        info=pg.evaluate("""() => {
          const out={docH:document.documentElement.scrollHeight, innerH:innerHeight,
                     htmlOv:getComputedStyle(document.documentElement).overflow,
                     bodyOv:getComputedStyle(document.body).overflow,
                     scrollers:[]};
          for (const el of document.querySelectorAll('body *')) {
            const s=getComputedStyle(el);
            if (s.overflowY==='auto'||s.overflowY==='scroll') {
              if (el.scrollHeight > el.clientHeight+20 && el.clientHeight>200)
                out.scrollers.push({sel:el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+'.'+[...el.classList].slice(0,2).join('.'),
                                    sh:el.scrollHeight, ch:el.clientHeight, pos:s.position, h:s.height});
            }
          }
          return out;
        }""")
        print(path, info['docH'], info['innerH'], 'html',info['htmlOv'],'body',info['bodyOv'])
        for s in info['scrollers'][:6]: print('   scroller',s)
        pg.mouse.move(700,450); pg.mouse.wheel(0,600); pg.wait_for_timeout(500)
        print('   after wheel scrollY',pg.evaluate('window.scrollY'))
    b.close()
