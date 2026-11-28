import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        page = await browser.new_page(viewport={"width": 1440, "height": 1050})

        print("1. Opening http://localhost:3000...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # Overview before refresh
        card_el = page.locator("text=Total Workloads").locator("../..")
        t_before = await card_el.inner_text()
        print("Overview Total Workloads BEFORE refresh:\n", t_before.strip())
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "overview_retained_final_before.png"))

        # Switch to Workloads tab before refresh
        print("2. Switching to Workloads tab...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)
        table_before = await page.locator("table").inner_text()
        print("Workloads table preview (lines):", len(table_before.splitlines()))

        # 3. Perform Page Refresh (Reload)
        print("3. Executing browser reload (F5 / Refresh)...")
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # 4. Check Overview tab AFTER refresh
        await page.locator("button:has-text('Overview')").first.click()
        await page.wait_for_timeout(2000)
        t_after = await page.locator("text=Total Workloads").locator("../..").inner_text()
        print("\n==========================================")
        print("Overview Total Workloads AFTER REFRESH:\n", t_after.strip())
        print("==========================================\n")
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "overview_retained_after_refresh.png"))
        print("Saved overview_retained_after_refresh.png")

        # 5. Check Workloads tab AFTER refresh
        print("5. Switching to Workloads tab after refresh...")
        await page.locator("button:has-text('Workloads')").first.click()
        await page.wait_for_timeout(2000)
        t_workloads_tab = await page.locator("text=executions recorded").inner_text()
        print("Workloads counter badge:", t_workloads_tab.strip())
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "workloads_history_retained_after_refresh.png"))
        print("Saved workloads_history_retained_after_refresh.png")

        await browser.close()
        print("E2E Verification Complete!")

if __name__ == "__main__":
    asyncio.run(main())
