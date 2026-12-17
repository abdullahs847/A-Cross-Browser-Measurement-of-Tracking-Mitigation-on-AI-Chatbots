
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path("data/browser_profiles/firefox_standard")
PROFILE_DIR.mkdir(parents=True, exist_ok=True)

with sync_playwright() as playwright:
    context = playwright.firefox.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR.resolve()),
        headless=False
    )

    print("Firefox Standard profile opened.")
    print("Open Settings > Privacy & Security manually.")
    print("Select Enhanced Tracking Protection: Standard.")

    input("After selecting Standard, press Enter here...")

    context.close()

print("Firefox Standard profile saved successfully.")
