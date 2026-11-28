import asyncio
import os
import urllib.request
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    print("Step 1: Ensuring baseline Eco-Sleep is active via API...")
    req = urllib.request.Request("http://127.0.0.1:8000/api/v1/aws/energy/eco-sleep/resume", data=b'', method='POST')
    urllib.request.urlopen(req)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("Step 2: Navigating to http://localhost:3000 ...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # Baseline Overview
        p1 = os.path.join(ARTIFACT_DIR, "step1_overview_baseline_eco_sleep.png")
        await page.screenshot(path=p1)
        print(f"Captured: {p1}")

        # Baseline Servers
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(2500)
        p2 = os.path.join(ARTIFACT_DIR, "step2_servers_baseline_eco_sleep.png")
        await page.screenshot(path=p2)
        print(f"Captured: {p2}")

        # Workloads tab
        print("Step 3: Navigating to Workloads tab...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)

        # Select Manual Directive for Mumbai
        print("Step 4: Selecting Manual Directive mode for Mumbai (ap-south-1)...")
        await page.locator("text='Choose a region myself (Manual Directive)'").first.click()
        await page.wait_for_timeout(500)
        selects = page.locator("select")
        await selects.nth(0).select_option("ap-south-1")
        await page.wait_for_timeout(500)

        # Dispatch manual workload to Mumbai
        print("Step 5: Dispatching workload to sleeping Mumbai node...")
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for AWS SSM execution & Auto-Wake...")
        await page.wait_for_timeout(10000)

        p3 = os.path.join(ARTIFACT_DIR, "step3_workload_mumbai_auto_woken.png")
        await page.screenshot(path=p3)
        print(f"Captured: {p3}")

        # Overview tab Auto-Wake
        print("Step 6: Navigating to Overview tab...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(3000)
        p4 = os.path.join(ARTIFACT_DIR, "step4_overview_auto_wake_verified.png")
        await page.screenshot(path=p4)
        print(f"Captured: {p4}")

        # Servers tab Auto-Wake
        print("Step 7: Navigating to Servers tab...")
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(3000)
        p5 = os.path.join(ARTIFACT_DIR, "step5_servers_auto_wake_verified.png")
        await page.screenshot(path=p5)
        print(f"Captured: {p5}")

        # Test Resume 0W Eco-Sleep button
        print("Step 8: Clicking [Resume 0W Eco-Sleep] button...")
        resume_btn = page.locator("button:has-text('Resume 0W Eco-Sleep')").first
        await resume_btn.click()
        await page.wait_for_timeout(4000)

        p6 = os.path.join(ARTIFACT_DIR, "step6_servers_eco_sleep_resumed.png")
        await page.screenshot(path=p6)
        print(f"Captured: {p6}")

        # Overview tab Resumed
        print("Step 9: Navigating back to Overview tab...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(3000)
        p7 = os.path.join(ARTIFACT_DIR, "step7_overview_eco_sleep_resumed.png")
        await page.screenshot(path=p7)
        print(f"Captured: {p7}")

        await browser.close()
        print("All steps completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
