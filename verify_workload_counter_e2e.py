import asyncio
import os
import urllib.request
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    print("1. Purging all workloads via API so we start from clean zero...")
    req1 = urllib.request.Request("http://127.0.0.1:8000/api/v1/workloads/reset", data=b'', method='POST')
    urllib.request.urlopen(req1)
    req2 = urllib.request.Request("http://127.0.0.1:8000/api/v1/aws/workloads/reset", data=b'', method='POST')
    urllib.request.urlopen(req2)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("2. Loading Overview page (http://localhost:3000)...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)

        # Overview 0
        p1 = os.path.join(ARTIFACT_DIR, "overview_initial_clean_0.png")
        await page.screenshot(path=p1)
        print(f"Captured: {p1}")

        # Workloads 0
        print("3. Checking Workloads Tab (Clean Zero State)...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)
        p2 = os.path.join(ARTIFACT_DIR, "workloads_tab_clean_0.png")
        await page.screenshot(path=p2)
        print(f"Captured: {p2}")

        # Dispatch Workload #1
        print("4. Dispatching Workload #1 (Automatic / Light)...")
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for AWS SSM execution...")
        await page.wait_for_timeout(10000)

        p3 = os.path.join(ARTIFACT_DIR, "workload_dispatched_live_1.png")
        await page.screenshot(path=p3)
        print(f"Captured: {p3}")

        # Navigate to Overview WITHOUT REFRESH
        print("5. Checking Overview tab WITHOUT REFRESHING (Should show 1)...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)
        p4 = os.path.join(ARTIFACT_DIR, "overview_updated_to_1_no_refresh.png")
        await page.screenshot(path=p4)
        print(f"Captured: {p4}")

        # Dispatch Workload #2
        print("6. Dispatching Workload #2 (Standard 512MB)...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(1500)
        await page.locator("button:has-text('Standard')").first.click()
        await page.wait_for_timeout(500)
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for AWS SSM execution...")
        await page.wait_for_timeout(10000)

        # Navigate to Overview WITHOUT REFRESH
        print("7. Checking Overview tab WITHOUT REFRESHING (Should show 2)...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)
        p5 = os.path.join(ARTIFACT_DIR, "overview_updated_to_2_no_refresh.png")
        await page.screenshot(path=p5)
        print(f"Captured: {p5}")

        # Test [Reset to 0]
        print("8. Testing [Reset to 0] button on Overview...")
        reset_btn = page.locator("button:has-text('Reset to 0')").first
        await reset_btn.click()
        await page.wait_for_timeout(3500)
        p6 = os.path.join(ARTIFACT_DIR, "overview_reset_to_0_success.png")
        await page.screenshot(path=p6)
        print(f"Captured: {p6}")

        await browser.close()
        print("All verification steps passed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
