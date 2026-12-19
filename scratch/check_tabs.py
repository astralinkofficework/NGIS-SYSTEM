import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w in [320,375,390,430]:
            pg=await b.new_page(viewport={"width":w,"height":844})
            await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html",wait_until="networkidle")
            await pg.wait_for_timeout(500)
            info=await pg.evaluate("""() => [...document.querySelectorAll('#srTabs button')].map(t=>{
              const r=t.getBoundingClientRect();
              const spans=[...t.querySelectorAll('span')];
              return {text:t.textContent.trim(),x:Math.round(r.x),right:Math.round(r.right),w:Math.round(r.width),
                      scrollW:t.scrollWidth,clientW:t.clientWidth,
                      spans:spans.map(s=>({txt:s.textContent.trim(),sw:s.scrollWidth,cw:s.clientWidth}))};
            })""")
            print(f"--- {w}px ---")
            for t in info: print(t)
            overlaps=[]
            for i in range(len(info)-1):
                if info[i]['right']>info[i+1]['x']: overlaps.append((info[i]['text'],info[i+1]['text']))
            clipped=[t['text'] for t in info if t['scrollW']>t['clientW']+1]
            print("overlaps:",overlaps,"clipped:",clipped)
            await pg.close()
        await b.close()
asyncio.run(main())
