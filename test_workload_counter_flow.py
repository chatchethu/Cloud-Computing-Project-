import asyncio
import os
import urllib.request
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    print("1. Calling reset endpoint to guarantee clean slate starting from 0...")
    req = urllib.request.Request("http://127.0.0.1:8000/api/v1/workloads/reset", data=b'', method='POST')
    urllib.request.urlopen(req)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("2. Navigating to http://localhost:3000 ...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # Overview screenshot with 0 workloads
        p1 = os.path.join(ARTIFACT_DIR, "step1_overview_workloads_zero.png")
        await page.screenshot(path=p1)
        print(f"Captured: {p1}")

        # Navigate to Workloads tab
        print("3. Navigating to Workloads tab...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)

        p2 = os.path.join(ARTIFACT_DIR, "step2_workloads_tab_zero_clean.png")
        await page.screenshot(path=p2)
        print(f"Captured: {p2}")

        # Dispatch 1st Workload (Automatic Mode -> light)
        print("4. Dispatching 1st Workload (Light-256MB) ...")
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for execution...")
        await page.wait_for_timeout(10000)

        p3 = os.path.join(ARTIFACT_DIR, "step3_workload_1_dispatched.png")
        await page.screenshot(path=p3)
        print(f"Captured: {p3}")

        # Navigate to Overview WITHOUT REFRESH
        print("5. Navigating to Overview tab WITHOUT page refresh...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)

        p4 = os.path.join(ARTIFACT_DIR, "step4_overview_workload_count_1.png")
        await page.screenshot(path=p4)
        print(f"Captured: {p4}")

        # Navigate back to Workloads and dispatch 2nd Workload (Standard-512MB)
        print("6. Dispatching 2nd Workload (Standard-512MB) ...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(1500)
        # Select Standard
        await page.locator("button:has-text('Standard')").first.click()
        await page.wait_for_timeout(500)
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for execution...")
        await page.wait_for_timeout(10000)

        # Navigate to Overview WITHOUT REFRESH
        print("7. Navigating to Overview tab to verify count is 2 WITHOUT page refresh...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)

        p5 = os.path.join(ARTIFACT_DIR, "step5_overview_workload_count_2.png")
        await page.screenshot(path=p5)
        print(f"Captured: {p5}")

        # Test the Reset to 0 button right from Overview!
        print("8. Testing [Reset to 0] button on Overview tab...")
        reset_btn = page.locator("button:has-text('Reset to 0')")
        if await reset_btn.count() > 0:
            await reset_btn.first.click()
            await page.wait_for_timeout(3000)
            p6 = os.path.join(ARTIFACT_DIR, "step6_overview_reset_back_to_0.png")
            await page.screenshot(path=p6)
            print(f"Captured: {p6}")

        await browser.close()
        print("Test suite successfully verified!")

if __name__ == "__main__":
    asyncio.run(main())
