from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
pages=[('pages/teacher/teacher-roster.html','roster'),('pages/admin/admin-users-students.html','users')]
with sync_playwright() as p:
    b=p.chromium.launch()
    for path,tag in pages:
        for w in (1440,390):
            ctx=b.new_context(viewport={'width':w,'height':900}); pg=ctx.new_page()
            pg.goto(BASE+'/'+path, wait_until='networkidle'); pg.wait_for_timeout(1400)
            el=pg.locator('.ngis-search, .hpd-search-input-wrap').first
            if el.count():
                box=el.bounding_box()
                print(tag,w,'search box',{k:round(v) for k,v in box.items()} if box else None)
                info=pg.evaluate("""()=>{const el=document.querySelector('.ngis-search,.hpd-search-input-wrap');if(!el)return null;const s=getComputedStyle(el);const i=el.querySelector('input');const si=i?getComputedStyle(i):null;return {h:s.height,rad:s.borderTopLeftRadius,pad:s.paddingLeft,gap:s.gap,fs:si?si.fontSize:null,inputH:si?si.height:null};}""")
                print('   computed',info)
            pg.screenshot(path=f'scratch/search_{tag}_{w}.png', clip={'x':0,'y':0,'width':w,'height':min(700,900)})
            ctx.close()
    b.close()
