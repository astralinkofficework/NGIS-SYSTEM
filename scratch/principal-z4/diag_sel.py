import asyncio, json
from playwright.async_api import async_playwright
BASE='http://127.0.0.1:3000'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':1440,'height':900})
        await ctx.add_init_script("""
          try{localStorage.setItem('ngis_token','mock-jwt-token-principal');
          localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));}catch(e){}
        """)
        pg=await ctx.new_page()
        await pg.goto(f'{BASE}/pages/principal/principal-incident-reports.html', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(2000)
        info=await pg.evaluate("""()=>{
          const sels=Array.from(document.querySelectorAll('.pe-op-filters select'));
          return sels.map(s=>{
            const cs=getComputedStyle(s);
            const r=s.getBoundingClientRect();
            return {w:Math.round(r.width), h:Math.round(r.height), cssW:cs.width, flex:cs.flex, minW:cs.minWidth, maxW:cs.maxWidth, alignSelf:cs.alignSelf, display:cs.display};
          });
        }""")
        print(json.dumps(info, indent=1))
        await b.close()
asyncio.run(main())
