import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\Chethan.T\.gemini\antigravity\brain\bcaa3d9a-9274-4caf-9e3e-9dd9ec7a01bf"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="chrome")
        context = await browser.new_context(viewport={"width": 1440, "height": 1100})
        page = await context.new_page()

        print("Navigating to http://localhost:3000...")
        await page.goto("http://localhost:3000", wait_until="domcontentloaded", timeout=25000)
        await page.wait_for_timeout(3500)

        # Switch to Workloads Tab
        print("Clicking on Workloads tab...")
        workloads_btn = page.locator('button:has-text("Workloads")')
        await workloads_btn.click()
        await page.wait_for_timeout(3000)

        run_btn = page.locator('button:has-text("Run Workload on AWS Fleet")')

        # 1. Run Light Task
        print("Selecting 🌱 Light Task preset...")
        light_btn = page.locator('button:has-text("Light Task")')
        await light_btn.click()
        await page.wait_for_timeout(1000)

        print("Executing Light Workload...")
        await run_btn.click()
        await page.wait_for_selector('text=Multi-Region Live Mathematical Scoring Matrix', timeout=40000)
        await page.wait_for_timeout(3000)

        shot1 = os.path.join(ARTIFACT_DIR, "workload_math_scoreboard_light.png")
        await page.screenshot(path=shot1, full_page=False)
        print(f"Captured {shot1}")

        # Scroll down to capture the Recent Multi-Region Workload History table clearly!
        print("Scrolling to Recent Multi-Region Workload History...")
        history_heading = page.locator('text=Recent Multi-Region Workload History')
        await history_heading.scroll_into_view_if_needed()
        await page.wait_for_timeout(1500)

        shot_hist = os.path.join(ARTIFACT_DIR, "workload_history_table_live.png")
        await page.screenshot(path=shot_hist, full_page=False)
        print(f"Captured {shot_hist}")

        await browser.close()
        print("Playwright verification finished successfully!")

if __name__ == "__main__":
    asyncio.run(main())
