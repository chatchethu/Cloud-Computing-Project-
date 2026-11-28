import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})
        await page.goto("http://localhost:3000", wait_until="networkidle")
        await page.wait_for_timeout(2000)
        
        # Check Overview
        text = await page.locator("body").inner_text()
        print("OVERVIEW TEXT:")
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        for l in lines[:40]:
            print("  ", l)
            
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(2000)
        text_servers = await page.locator("body").inner_text()
        print("\nSERVERS TEXT:")
        lines_s = [line.strip() for line in text_servers.split("\n") if line.strip()]
        for l in lines_s[:40]:
            print("  ", l)
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
