import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel='chrome')
        page = await browser.new_page(viewport={'width': 1440, 'height': 1050})
        await page.goto('http://localhost:3000', wait_until='networkidle')
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(2000)
        
        # print table rows
        rows = await page.locator('table tr').all_inner_texts()
        print('TABLE ROWS:')
        for r in rows:
            print('  ROW:', r.replace('\n', ' | '))
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
