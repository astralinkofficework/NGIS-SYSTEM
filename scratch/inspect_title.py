import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html", wait_until="networkidle")
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send("DOM.enable"); await cdp.send("CSS.enable")
        doc = await cdp.send("DOM.getDocument")
        node = await cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": ".sr-page-title"})
        rules = await cdp.send("CSS.getMatchedStylesForNode", {"nodeId": node["nodeId"]})
        for r in rules.get("matchedCSSRules", []):
            sel = r["rule"]["selectorList"]["text"]
            props = {p["name"]:p["value"] for p in r["rule"]["style"].get("cssProperties",[]) if p["name"]=="font-size"}
            if props: print(sel[:140], "=>", props)
        await b.close()
asyncio.run(main())
