
from pathlib import Path
from playwright.sync_api import sync_playwright


BROWSERS = {
    "chrome": {
        "name": "Google Chrome",
        "engine": "chromium",
        "path": r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    },
    "firefox": {
        "name": "Mozilla Firefox",
        "engine": "firefox",
        "path": None
    },
    "brave": {
        "name": "Brave Browser",
        "engine": "chromium",
        "path": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
    }
}


def launch_browser(playwright, browser_name):
    """Launch the selected browser."""

    if browser_name not in BROWSERS:
        raise ValueError(f"Unsupported browser: {browser_name}")

    config = BROWSERS[browser_name]
    engine = getattr(playwright, config["engine"])

    launch_options = {
        "headless": False
    }

    if browser_name == "firefox":
        browser = engine.launch(**launch_options)

    else:
        executable = Path(config["path"])

        if not executable.exists():
            raise FileNotFoundError(
                f"Browser not found: {executable}"
            )

        if browser_name == "chrome":
            browser = engine.launch(
                channel="chrome",
                **launch_options
            )
        else:
            browser = engine.launch(
                executable_path=str(executable),
                **launch_options
            )

    print(f"Browser: {config['name']}")
    print(f"Version: {browser.version}")

    return browser


if __name__ == "__main__":

    with sync_playwright() as playwright:

        for name in BROWSERS:

            print(f"\nTesting {name}...")

            browser = launch_browser(playwright, name)
            browser.close()

            print("Launch successful!")
