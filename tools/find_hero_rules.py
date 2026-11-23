import asyncio
import json
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        client = await page.context.new_cdp_session(page)
        await page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student')
        await page.wait_for_timeout(1000)

        # Enable CSS and DOM
        await client.send('DOM.enable')
        await client.send('CSS.enable')

        # Get root document
        doc = await client.send('DOM.getDocument')
        # Find header.hero
        node = await client.send('DOM.querySelector', {
            'nodeId': doc['root']['nodeId'],
            'selector': 'header.hero'
        })
        node_id = node['nodeId']

        # Get matched styles
        styles = await client.send('CSS.getMatchedStylesForNode', {'nodeId': node_id})
        
        print("=== MATCHED CSS RULES FOR header.hero ===")
        for match in styles.get('matchedCSSRules', []):
            rule = match['rule']
            selector = rule['selectorList']['text']
            css_properties = rule['style']['cssProperties']
            bg_props = [p for p in css_properties if 'background' in p['name']]
            if bg_props:
                print(f"Selector: {selector} (from {rule.get('origin', '')})")
                for p in bg_props:
                    print(f"   {p['name']}: {p['value']} {'!important' if p.get('important') else ''}")

        await browser.close()

asyncio.run(main())
