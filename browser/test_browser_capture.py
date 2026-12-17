
import json
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright
from browser.browser_manager import launch_browser

OUTPUT_DIR = Path("data/raw_logs/browser_tests")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    browser_name = input(
        "Choose browser (chrome/firefox/brave): "
    ).strip().lower()

    network_events = []
    browser = None
    context = None

    try:
        with sync_playwright() as playwright:
            browser = launch_browser(playwright, browser_name)
            context = browser.new_context()
            page = context.new_page()

            def capture_request(request):
                network_events.append({
                    "event": "request",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "url": request.url,
                    "method": request.method,
                    "resource_type": request.resource_type
                })

            def capture_response(response):
                network_events.append({
                    "event": "response",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "url": response.url,
                    "status": response.status
                })

            def capture_failed_request(request):
                network_events.append({
                    "event": "request_failed",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "url": request.url,
                    "method": request.method,
                    "failure": request.failure
                })

            page.on("request", capture_request)
            page.on("response", capture_response)
            page.on("requestfailed", capture_failed_request)

            print("\nOpening test website...")

            try:
                page.goto(
                    "https://example.com",
                    wait_until="domcontentloaded",
                    timeout=30000
                )
                page.wait_for_timeout(5000)
                print("Website remained open during capture.")

            except Exception as error:
                print("Capture warning:", error)

            filename = (
                f"{browser_name}_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )

            output_file = OUTPUT_DIR / filename

            with output_file.open("w", encoding="utf-8") as file:
                json.dump(network_events, file, indent=4)

            print("\nCollection completed!")
            print("Browser:", browser_name)
            print("Network events:", len(network_events))
            print("Saved:", output_file.resolve())

            context.close()
            browser.close()

    except Exception as error:
        print("\nCollector error:", error)


if __name__ == "__main__":
    main()
