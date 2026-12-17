
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path("data/browser_profiles/firefox_strict")
PROFILE_DIR.mkdir(parents=True, exist_ok=True)

with sync_playwright() as playwright:
    context = playwright.firefox.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR.resolve()),
        headless=False
    )

    print("Firefox Strict profile opened.")
    print("Open Settings > Privacy & Security.")
    print("Select Enhanced Tracking Protection: Strict.")

    input("After selecting Strict, press Enter here...")

    context.close()

print("Firefox Strict profile saved successfully.")
