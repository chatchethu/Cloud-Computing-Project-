import asyncio
import os
import urllib.request
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    # 1. Reset Eco-Sleep state so Mumbai begins in Eco-Sleep
    print("Resetting Eco-Sleep mode via API...")
    req = urllib.request.Request("http://127.0.0.1:8000/api/v1/aws/energy/eco-sleep/resume", data=b'', method='POST')
    urllib.request.urlopen(req)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("Navigating to http://localhost:3000 ...")
        await page.goto("http://localhost:3000", wait_until="networkidle")
        await page.wait_for_timeout(2000)

        # 2. Click Workloads Tab
        print("Clicking Workloads tab...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(1500)

        # 3. Select Manual Directive Mode and choose Mumbai
        print("Selecting Manual Directive mode for Mumbai...")
        await page.locator("text='Choose a region myself (Manual Directive)'").first.click()
        await page.wait_for_timeout(500)
        selects = page.locator("select")
        await selects.nth(0).select_option("ap-south-1")
        await page.wait_for_timeout(500)

        # 4. Click Run Workload on AWS Fleet to dispatch to Mumbai
        print("Dispatching manual workload to Mumbai...")
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for AWS SSM execution & Auto-Wake...")
        await page.wait_for_timeout(9000)

        # 5. Navigate to Overview page to verify UI update
        print("Navigating to Overview tab...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(3000)

        overview_path = os.path.join(ARTIFACT_DIR, "overview_after_mumbai_autowake.png")
        await page.screenshot(path=overview_path)
        print(f"Captured Overview Auto-Wake screenshot: {overview_path}")

        # 6. Navigate to Servers page to verify UI update
        print("Navigating to Servers tab...")
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(3000)

        servers_path = os.path.join(ARTIFACT_DIR, "servers_after_mumbai_autowake.png")
        await page.screenshot(path=servers_path)
        print(f"Captured Servers Auto-Wake screenshot: {servers_path}")

        # 7. Click Resume 0W Eco-Sleep button
        print("Clicking Resume 0W Eco-Sleep button...")
        resume_btn = page.locator("button:has-text('Resume 0W Eco-Sleep')").first
        await resume_btn.click()
        await page.wait_for_timeout(3000)

        resumed_path = os.path.join(ARTIFACT_DIR, "servers_resumed_eco_sleep.png")
        await page.screenshot(path=resumed_path)
        print(f"Captured Servers Resumed screenshot: {resumed_path}")

        await browser.close()
        print("Complete Auto-Wake verification finished successfully!")

if __name__ == "__main__":
    asyncio.run(main())
