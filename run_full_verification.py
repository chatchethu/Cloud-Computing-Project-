import asyncio
import os
import urllib.request
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    print("1. Resetting Eco-Sleep mode via API...")
    req = urllib.request.Request("http://127.0.0.1:8000/api/v1/aws/energy/eco-sleep/resume", data=b'', method='POST')
    urllib.request.urlopen(req)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("2. Navigating to http://localhost:3000 ...")
        await page.goto("http://localhost:3000", wait_until="networkidle")
        await page.wait_for_timeout(2500)

        # Baseline Overview (Eco-sleep active)
        baseline_overview = os.path.join(ARTIFACT_DIR, "step1_overview_baseline_eco_sleep.png")
        await page.screenshot(path=baseline_overview)
        print(f"Captured Baseline Overview: {baseline_overview}")

        # Baseline Servers (Mumbai in 0W sleep)
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(2000)
        baseline_servers = os.path.join(ARTIFACT_DIR, "step2_servers_baseline_eco_sleep.png")
        await page.screenshot(path=baseline_servers)
        print(f"Captured Baseline Servers: {baseline_servers}")

        # Go to Workloads tab
        print("3. Navigating to Workloads tab...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(1500)

        # Select Manual Directive mode for Mumbai
        print("4. Selecting Manual Directive mode for Mumbai...")
        await page.locator("text='Choose a region myself (Manual Directive)'").first.click()
        await page.wait_for_timeout(500)
        selects = page.locator("select")
        await selects.nth(0).select_option("ap-south-1")
        await page.wait_for_timeout(500)

        # Dispatch manual workload to Mumbai
        print("5. Dispatching manual workload to Mumbai (ap-south-1)...")
        await page.locator("button:has-text('Run Workload on AWS Fleet')").first.click()
        print("Waiting for AWS SSM execution & Auto-Wake...")
        await page.wait_for_timeout(10000)

        # Capture Workloads page post-dispatch
        workloads_woken = os.path.join(ARTIFACT_DIR, "step3_workload_mumbai_auto_woken.png")
        await page.screenshot(path=workloads_woken)
        print(f"Captured Workloads Post-Dispatch: {workloads_woken}")

        # Navigate to Overview page to verify Auto-Wake state
        print("6. Navigating to Overview tab...")
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(3000)

        overview_woken = os.path.join(ARTIFACT_DIR, "step4_overview_auto_wake_verified.png")
        await page.screenshot(path=overview_woken)
        print(f"Captured Overview Auto-Wake screenshot: {overview_woken}")

        # Navigate to Servers page to verify Auto-Wake state
        print("7. Navigating to Servers tab...")
        await page.locator("button:has-text('Servers')").first.click()
        await page.wait_for_timeout(3000)

        servers_woken = os.path.join(ARTIFACT_DIR, "step5_servers_auto_wake_verified.png")
        await page.screenshot(path=servers_woken)
        print(f"Captured Servers Auto-Wake screenshot: {servers_woken}")

        # 8. Test clicking [ Resume 0W Eco-Sleep ] button
        print("8. Testing [Resume 0W Eco-Sleep] button...")
        resume_btn = page.locator("button:has-text('Resume 0W Eco-Sleep')")
        if await resume_btn.count() > 0:
            await resume_btn.first.click()
            print("Clicked [Resume 0W Eco-Sleep]. Waiting for state reset...")
            await page.wait_for_timeout(3500)
            
            servers_resumed = os.path.join(ARTIFACT_DIR, "step6_servers_eco_sleep_resumed.png")
            await page.screenshot(path=servers_resumed)
            print(f"Captured Servers Resumed screenshot: {servers_resumed}")

            # Verify Overview page returns to Eco-Sleep
            await page.locator("button:has-text('Overview')").first.click()
            await page.wait_for_timeout(2500)
            overview_resumed = os.path.join(ARTIFACT_DIR, "step7_overview_eco_sleep_resumed.png")
            await page.screenshot(path=overview_resumed)
            print(f"Captured Overview Resumed screenshot: {overview_resumed}")
        else:
            print("WARNING: Resume button not found!")

        await browser.close()
        print("End-to-End verification complete!")

if __name__ == "__main__":
    asyncio.run(main())
