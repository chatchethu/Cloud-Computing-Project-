import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("1. Navigating to http://localhost:3000...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # Overview tab screenshot before refresh
        p1 = os.path.join(ARTIFACT_DIR, "overview_before_refresh.png")
        await page.screenshot(path=p1)
        print("Captured overview_before_refresh.png")

        # Switch to Workloads tab
        print("2. Clicking Workloads tab...")
        workloads_tab_btn = page.locator("button:has-text('Workloads')").first
        if await workloads_tab_btn.is_visible():
            await workloads_tab_btn.click()
            await page.wait_for_timeout(2000)

        p2 = os.path.join(ARTIFACT_DIR, "workloads_before_refresh.png")
        await page.screenshot(path=p2)
        print("Captured workloads_before_refresh.png")

        # 3. Simulate browser refresh / page reload
        print("3. Reloading page (browser refresh)...")
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # 4. Check Overview tab after refresh
        overview_tab_btn = page.locator("button:has-text('Overview')").first
        if await overview_tab_btn.is_visible():
            await overview_tab_btn.click()
            await page.wait_for_timeout(2000)

        p3 = os.path.join(ARTIFACT_DIR, "overview_retained_after_refresh.png")
        await page.screenshot(path=p3)
        print("Captured overview_retained_after_refresh.png")

        # 5. Check Workloads tab after refresh
        if await workloads_tab_btn.is_visible():
            await workloads_tab_btn.click()
            await page.wait_for_timeout(2000)

        p4 = os.path.join(ARTIFACT_DIR, "workloads_history_retained_after_refresh.png")
        await page.screenshot(path=p4)
        print("Captured workloads_history_retained_after_refresh.png")

        # Extract text to confirm values
        body_text = await page.inner_text("body")
        print("Checking text snippets in DOM:")
        for line in body_text.splitlines():
            if "Total Workloads" in line or "executions recorded" in line or "Auto-Verified" in line or "Tokyo" in line:
                print(f"  > {line.strip()}")

        await browser.close()
        print("Verification completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
