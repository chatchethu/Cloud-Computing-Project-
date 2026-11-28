import asyncio
import os
import urllib.request
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})
        await page.goto("http://localhost:3000", wait_until="networkidle")

        # Workloads
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(1000)
        await page.locator("text='Choose a region myself (Manual Directive)'").first.click()
        await page.wait_for_timeout(500)
        selects = page.locator("select")
        await selects.nth(0).select_option("ap-south-1")
        await page.wait_for_timeout(500)
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        await page.wait_for_timeout(10000)

        # Overview
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)
        overview_text = await page.locator("body").inner_text()
        print("OVERVIEW AUTO-WAKE CHECK:")
        print("Contains '4 Active'?", "4 Active" in overview_text or "4 Active Workers" in overview_text)
        print("Contains 'Mumbai Woken'?", "Mumbai Woken" in overview_text or "WOKEN" in overview_text)
        print("Contains '18.'?", "18." in overview_text)

        # Servers
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(2000)
        servers_text = await page.locator("body").inner_text()
        print("\nSERVERS AUTO-WAKE CHECK:")
        print("Contains 'AUTO-WAKE ACTIVE'?", "AUTO-WAKE ACTIVE" in servers_text or "WOKEN" in servers_text)
        print("Contains 'Resume 0W Eco-Sleep'?", "Resume 0W Eco-Sleep" in servers_text)
        print("Contains 'ACTIVE (WOKEN)'?", "ACTIVE (WOKEN)" in servers_text)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
