import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        p1 = os.path.join(ARTIFACT_DIR, "browser_live_overview.png")
        await page.screenshot(path=p1)
        print("Captured live overview:", p1)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
