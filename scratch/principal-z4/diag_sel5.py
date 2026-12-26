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
          const sel=document.querySelector('.pe-op-filters select');
          const chain=[]; let e=sel;
          while(e && e!==document.documentElement){ chain.push(e.tagName+(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\\s+/).join('.'):'')); e=e.parentElement; }
          const cs=getComputedStyle(sel);
          return {chain, width:cs.width, flexBasis:cs.flexBasis, flexGrow:cs.flexGrow, flexShrink:cs.flexShrink, minW:cs.minWidth, maxW:cs.maxWidth, boxSizing:cs.boxSizing, display:cs.display};
        }""")
        print(json.dumps(info, indent=1))
        await b.close()
asyncio.run(main())
