
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path("data/browser_profiles/brave_default")
PROFILE_DIR.mkdir(parents=True, exist_ok=True)

BRAVE_PATH = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"

with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR.resolve()),
        executable_path=BRAVE_PATH,
        headless=False
    )

    print("Brave Default profile opened.")
    print("Open brave://settings/shields")
    print("Set Trackers & ads blocking to Standard.")

    input("After configuring Default Shields, press Enter here...")

    context.close()

print("Brave Default profile saved successfully.")
