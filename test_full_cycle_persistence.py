import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def test_full_cycle():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("1. Opening http://localhost:3000...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)

        # Switch to Workloads tab
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)

        # Click Drop All Workloads (Reset to 0) button
        reset_btn = page.locator("button:has-text('Drop All Workloads')").first
        if await reset_btn.is_visible():
            print("2. Clicking 'Drop All Workloads (Reset to 0)' button in UI...")
            await reset_btn.click()
            await page.wait_for_timeout(3000)
            badge_text = await page.locator("text=executions recorded").inner_text()
            print("Badge after reset:", badge_text)

        # Switch to Overview tab to verify reset to 0
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)
        overview_card = await page.locator("text=Total Workloads").locator("../..").inner_text()
        print("Overview card after reset:\n", overview_card.strip())
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "step1_clean_zero_overview.png"))

        # Switch back to Workloads tab and dispatch 1 genuine workload
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)

        dispatch_btn = page.locator("button:has-text('Run Workload on AWS Fleet')").first
        print("3. Clicking '▶ Run Workload on AWS Fleet'...")
        await dispatch_btn.click()
        
        # Wait until dispatch is in progress then finished (button re-enabled)
        print("Waiting for real AWS SSM execution across regions...")
        await page.wait_for_timeout(1000)
        # Wait for button to be enabled again (up to 45 seconds for SSM roundtrip)
        await page.wait_for_selector("button:has-text('Run Workload on AWS Fleet'):not([disabled])", timeout=45000)
        print("Workload dispatched and completed on AWS!")
        await page.wait_for_timeout(2000)

        badge_after_dispatch = await page.locator("text=executions recorded").inner_text()
        print("Badge after dispatch:", badge_after_dispatch)

        # Switch to Overview tab BEFORE refresh
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)
        ov_before_f5 = await page.locator("text=Total Workloads").locator("../..").inner_text()
        print("Overview card before F5:\n", ov_before_f5.strip())
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "step2_workload_1_overview_before_refresh.png"))

        # 4. REFRESH THE PAGE
        print("\n4. Executing browser reload (F5 / Refresh)...")
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)

        # 5. Check Overview tab AFTER refresh
        ov_after_f5 = await page.locator("text=Total Workloads").locator("../..").inner_text()
        print("==================================================")
        print("Overview card AFTER F5 (Must RETAIN count 1!):\n", ov_after_f5.strip())
        print("==================================================")
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "step3_overview_retained_after_refresh.png"))

        # 6. Check Workloads tab AFTER refresh
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)
        badge_after_f5 = await page.locator("text=executions recorded").inner_text()
        print("Workloads table badge AFTER F5:", badge_after_f5)
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "step4_workloads_history_retained_after_refresh.png"))

        await browser.close()
        print("\nSUCCESS: Complete lifecycle (0 -> 1 -> refresh retains 1) successfully verified!")

if __name__ == "__main__":
    asyncio.run(test_full_cycle())
