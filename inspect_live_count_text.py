import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)

        # Print Overview Total Workloads text
        text = await page.locator("body").inner_text()
        for line in text.split("\n"):
            if "Total Workloads" in line or "Real AWS Executions" in line or "Ready for Execution" in line:
                print("Line:", line)

        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(1500)
        text_w = await page.locator("body").inner_text()
        for line in text_w.split("\n"):
            if "executions recorded" in line or "Recent Multi-Region" in line:
                print("Workloads Tab Line:", line)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
