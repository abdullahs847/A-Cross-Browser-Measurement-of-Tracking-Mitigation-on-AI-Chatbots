
import json
import re
import msvcrt
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from browser.browser_config import BROWSER_CONFIGURATIONS


BASE_DIR = Path("data/raw_logs")
CONFIG_FILE = Path("experiments/experiment_config.json")

BRAVE_PATH = (
    r"C:\Program Files\BraveSoftware"
    r"\Brave-Browser\Application\brave.exe"
)

MAX_BODY_SIZE = 100_000

TEXT_CONTENT_TYPES = (
    "text/",
    "application/json",
    "application/javascript",
    "application/xml",
    "application/x-www-form-urlencoded",
)

# Explicitly approved service-worker domain roots.
# Google Gemini is excluded because Google domains are shared
# across multiple services and cannot safely identify Gemini.
SERVICE_WORKER_DOMAIN_ROOTS = {
    "chatgpt": "chatgpt.com",
    "qwen_chat": "qwen.ai",
    "perplexity": "perplexity.ai",
    "manus": "manus.im",
    "genspark": "genspark.ai",
    "google_gemini": None,
}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def wait_for_console_input(page, prompt):
    print(prompt, end="", flush=True)
    characters = []

    while True:
        page.wait_for_timeout(100)

        if not msvcrt.kbhit():
            continue

        char = msvcrt.getwch()

        if char in ("\r", "\n"):
            print()
            return "".join(characters).strip()

        elif char == "\x03":
            raise KeyboardInterrupt

        elif char == "\b":
            if characters:
                characters.pop()
                print("\b \b", end="", flush=True)

        elif char.isprintable():
            characters.append(char)
            print(char, end="", flush=True)


def load_config():
    with CONFIG_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def safe_name(value):
    return re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        value
    ).strip("_").lower()


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def main():
    config = load_config()
    settings = config["experiment_settings"]
    privacy = config["privacy_analysis"]
    chatbots = config["chatbots"]

    trials = settings["trials_per_combination"]
    duration = settings["capture_duration_seconds"]
    login_condition = settings["login_condition"]

    # Prevent accidentally collecting data under the wrong condition.
    if login_condition != "logged_in":
        print(
            "\nERROR: This version of the experiment is configured "
            "for logged-in testing."
        )
        print("Current login condition:", login_condition)
        print("Update experiment_config.json before continuing.")
        return

    print("\nAVAILABLE BROWSER CONDITIONS")

    for condition in BROWSER_CONFIGURATIONS:
        print("-", condition)

    selected = input(
        "\nChoose browser condition: "
    ).strip().lower()

    if selected not in BROWSER_CONFIGURATIONS:
        print("Invalid browser condition.")
        return

    browser_config = BROWSER_CONFIGURATIONS[selected]

    profile_path = Path(
        browser_config["profile_path"]
    ).resolve()

    profile_path.mkdir(parents=True, exist_ok=True)

    batch_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_dir = BASE_DIR / f"{selected}_{batch_id}"
    output_dir.mkdir(parents=True, exist_ok=False)

    chatbot_data = {}

    for index, chatbot in enumerate(chatbots, start=1):
        slug = safe_name(chatbot["name"])

        chatbot_data[slug] = {
            "name": chatbot["name"],
            "website": chatbot["website_url"],
            "tab_number": index,
            "initial_events": [],
            "trial_events": {
                str(number): []
                for number in range(1, trials + 1)
            },
            "page": None,
            "login_status": "not_checked",
            "trial_status": {
                str(number): "not_started"
                for number in range(1, trials + 1)
            },
            "errors": [],
        }

    active_trial = {}
    unattributed_events = []

    closing = False
    browser_version = "Unknown"
    context = None

    current_trial_checkpoint = None
    batch_status = "completed"

    # --------------------------------------------------
    # REQUEST ATTRIBUTION
    # --------------------------------------------------

    def identify_slug(request):
        # 1. Primary attribution: identify the originating page.
        try:
            request_page = request.frame.page

            for slug, data in chatbot_data.items():
                if request_page == data["page"]:
                    return slug

        except Exception:
            pass

        # 2. Fallback: identify service-worker requests.
        try:
            worker = request.service_worker

            if worker is None:
                return None

            worker_host = urlsplit(worker.url).hostname

            if not worker_host:
                return None

            matching_slugs = []

            for slug, data in chatbot_data.items():
                domain_root = SERVICE_WORKER_DOMAIN_ROOTS.get(
                    slug
                )

                # Do not guess for services without an
                # explicitly approved service-worker domain.
                if not domain_root:
                    continue

                # Match the registered domain and its subdomains.
                if (
                    worker_host == domain_root
                    or worker_host.endswith("." + domain_root)
                ):
                    matching_slugs.append(slug)

            # Attribute only when exactly one chatbot matches.
            if len(matching_slugs) == 1:
                return matching_slugs[0]

        except Exception:
            pass

        # 3. Preserve uncertain events as unattributed.
        return None

    def store_event(request, event):
        slug = identify_slug(request)

        if slug is None:
            event["attribution"] = "unattributed"
            unattributed_events.append(event)
            return

        event["chatbot"] = chatbot_data[slug]["name"]

        trial_number = active_trial.get(slug)

        if trial_number is None:
            chatbot_data[slug]["initial_events"].append(event)
        else:
            chatbot_data[slug]["trial_events"][
                str(trial_number)
            ].append(event)

    # --------------------------------------------------
    # NETWORK EVENT HANDLERS
    # --------------------------------------------------

    def record_request(request):
        if closing:
            return

        try:
            event = {
                "event": "request",
                "timestamp": timestamp(),
                "url": request.url,
                "method": request.method,
                "resource_type": request.resource_type,
            }

            if privacy["capture_request_headers"]:
                try:
                    event["headers"] = request.all_headers()
                except Exception as error:
                    event["headers_error"] = str(error)

            if privacy["capture_request_payloads"]:
                try:
                    event["post_data"] = request.post_data
                except Exception as error:
                    event["post_data_error"] = str(error)

            store_event(request, event)

        except Exception as error:
            print("Request capture warning:", error)

    def record_response(response):
        if closing:
            return

        event = {
            "event": "response",
            "timestamp": timestamp(),
            "url": response.url,
            "status": response.status,
            "status_text": response.status_text,
        }

        try:
            headers = {}

            if privacy["capture_response_headers"]:
                try:
                    headers = response.all_headers()
                    event["headers"] = headers
                except Exception as error:
                    event["headers_error"] = str(error)

            content_type = headers.get(
                "content-type", ""
            ).lower()

            event["content_type"] = content_type or None

            if content_type.startswith("text/event-stream"):
                event["body_skipped_reason"] = (
                    "Streaming response"
                )

            elif (
                privacy["capture_response_bodies"]
                and any(
                    content_type.startswith(prefix)
                    for prefix in TEXT_CONTENT_TYPES
                )
            ):
                try:
                    body = response.body()

                    event["body_truncated"] = (
                        len(body) > MAX_BODY_SIZE
                    )

                    event["response_body"] = (
                        body[:MAX_BODY_SIZE].decode(
                            "utf-8",
                            errors="replace"
                        )
                    )

                except Exception as error:
                    event["body_error"] = str(error)

            store_event(response.request, event)

        except Exception as error:
            print("Response capture warning:", error)

    def record_failed_request(request):
        if closing:
            return

        try:
            event = {
                "event": "request_failed",
                "timestamp": timestamp(),
                "url": request.url,
                "method": request.method,
                "resource_type": request.resource_type,
                "failure": request.failure,
            }

            store_event(request, event)

        except Exception as error:
            print("Failed-request capture warning:", error)

    def add_marker(slug, trial_number, marker_name):
        event = {
            "event": "manual_marker",
            "marker": marker_name,
            "timestamp": timestamp(),
            "chatbot": chatbot_data[slug]["name"],
            "trial_number": trial_number,
        }

        chatbot_data[slug]["trial_events"][
            str(trial_number)
        ].append(event)

    # --------------------------------------------------
    # TRIAL CHECKPOINT FUNCTION
    # --------------------------------------------------

    def save_trial_data(
        slug,
        trial_number,
        status,
        interaction_start=None,
        interaction_end=None,
    ):
        data = chatbot_data[slug]

        data["trial_status"][str(trial_number)] = status

        trial_dir = (
            output_dir
            / slug
            / f"trial_{trial_number}"
        )

        trial_events = data["trial_events"][
            str(trial_number)
        ]

        save_json(
            trial_dir / "network_capture.json",
            trial_events,
        )

        metadata = {
            "experiment_id": (
                f"{batch_id}_{slug}_trial_{trial_number}"
            ),
            "project_id": config["project_id"],
            "project_name": config["project_name"],
            "study_phase": "main",
            "chatbot": data["name"],
            "trial_number": trial_number,
            "collection_time_utc": timestamp(),
            "selected_condition": selected,
            "browser": browser_config["name"],
            "browser_version": browser_version,
            "browser_configuration": (
                browser_config["protection"]
            ),
            "protection_verification_status": (
                "not_programmatically_verified"
            ),
            "profile_path": str(profile_path),
            "website": data["website"],
            "login_condition": login_condition,
            "login_status": data["login_status"],
            "interaction_start_utc": interaction_start,
            "interaction_end_utc": interaction_end,
            "interaction_status": status,
            "total_network_events": len(trial_events),
            "privacy_settings": privacy,
            "capture_error": None,
        }

        save_json(
            trial_dir / "experiment_metadata.json",
            metadata,
        )

    # --------------------------------------------------
    # BROWSER LAUNCH
    # --------------------------------------------------

    try:
        with sync_playwright() as playwright:
            browser_name = browser_config["browser"]

            if browser_name == "firefox":
                browser_engine = playwright.firefox
                launch_options = {}

            else:
                browser_engine = playwright.chromium
                launch_options = {}

                if browser_name == "chrome":
                    launch_options["channel"] = "chrome"

                elif browser_name == "brave":
                    launch_options["executable_path"] = (
                        BRAVE_PATH
                    )

            launch_options["headless"] = False

            context = browser_engine.launch_persistent_context(
                user_data_dir=str(profile_path),
                **launch_options,
            )

            browser = context.browser

            if browser:
                browser_version = browser.version

            context.on("request", record_request)
            context.on("response", record_response)
            context.on("requestfailed", record_failed_request)

            # --------------------------------------------------
            # OPEN ALL CHATBOT TABS
            # --------------------------------------------------

            print("\nOpening all chatbot websites...")

            existing_pages = context.pages
            pages = []

            for index, chatbot in enumerate(chatbots):
                slug = safe_name(chatbot["name"])

                if index == 0 and existing_pages:
                    page = existing_pages[0]
                else:
                    page = context.new_page()

                pages.append(page)
                chatbot_data[slug]["page"] = page

            for index, chatbot in enumerate(chatbots):
                slug = safe_name(chatbot["name"])
                page = pages[index]

                print(
                    f"\n[{index + 1}/{len(chatbots)}] "
                    f"Opening {chatbot['name']}..."
                )

                try:
                    page.goto(
                        chatbot["website_url"],
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

                    page.wait_for_timeout(
                        duration * 1000
                    )

                    print("Page loaded.")

                except Exception as error:
                    chatbot_data[slug]["errors"].append(
                        f"Navigation error: {error}"
                    )

                    print("Navigation warning:", error)

            for page in existing_pages[1:]:
                if page not in pages:
                    try:
                        page.close()
                    except Exception:
                        pass

            # --------------------------------------------------
            # SAVE INITIAL PAGE-LOAD CAPTURES
            # --------------------------------------------------

            for slug, data in chatbot_data.items():
                initial_dir = (
                    output_dir
                    / slug
                    / "initial_page_load"
                )

                save_json(
                    initial_dir / "network_capture.json",
                    data["initial_events"],
                )

                save_json(
                    initial_dir / "experiment_metadata.json",
                    {
                        "project_id": config["project_id"],
                        "project_name": config["project_name"],
                        "study_phase": "main",
                        "chatbot": data["name"],
                        "website": data["website"],
                        "login_condition": login_condition,
                        "login_status": (
                            "not_checked_at_initial_load"
                        ),
                        "selected_condition": selected,
                        "browser": browser_config["name"],
                        "browser_version": browser_version,
                        "browser_configuration": (
                            browser_config["protection"]
                        ),
                        "protection_verification_status": (
                            "not_programmatically_verified"
                        ),
                        "profile_path": str(profile_path),
                        "capture_type": (
                            "initial_page_load_before_login_verification"
                        ),
                        "initial_page_wait_seconds": duration,
                        "total_network_events": len(
                            data["initial_events"]
                        ),
                        "navigation_errors": data["errors"],
                        "collection_time_utc": timestamp(),
                    },
                )

            # --------------------------------------------------
            # LOGIN VERIFICATION
            # --------------------------------------------------

            print("\n========================================")
            print("LOGIN VERIFICATION")
            print("========================================")
            print("The study uses logged-in chatbot sessions.")
            print("Sign in manually using your existing accounts.")
            print("Do not share passwords or authentication codes.")
            print("Use the same email identity across all services.")
            print(
                "If a browser profile already has a valid session, "
                "you do not need to sign in again."
            )

            for index, chatbot in enumerate(chatbots):
                slug = safe_name(chatbot["name"])
                data = chatbot_data[slug]
                page = pages[index]

                print("\n----------------------------------------")
                print(f"CHATBOT {index + 1}: {data['name']}")
                print(f"Browser tab: {index + 1}")
                print(f"Website: {data['website']}")
                print("----------------------------------------")

                login_choice = wait_for_console_input(
                    page,
                    "Are you currently signed in and able to use "
                    "this chatbot? [Y]es / [N]o: "
                ).strip().lower()

                if login_choice in ("y", "yes"):
                    data["login_status"] = "logged_in_accessible"

                else:
                    data["login_status"] = "login_pending"

                    print(
                        "\nPlease switch to the browser tab and "
                        "sign in manually."
                    )

                    wait_for_console_input(
                        page,
                        "After signing in successfully, "
                        "press Enter here."
                    )

                    confirmation = wait_for_console_input(
                        page,
                        "Can you now use the chatbot while signed in? "
                        "[Y]es / [N]o: "
                    ).strip().lower()

                    if confirmation in ("y", "yes"):
                        data["login_status"] = (
                            "logged_in_accessible"
                        )
                    else:
                        data["login_status"] = "login_failed"

                print(
                    "Recorded login status:",
                    data["login_status"]
                )

                if data["login_status"] != "logged_in_accessible":
                    print(
                        "This chatbot will be skipped because "
                        "logged-in access was not confirmed."
                    )

            # --------------------------------------------------
            # SAVE LOGIN VERIFICATION RESULTS
            # --------------------------------------------------

            for slug, data in chatbot_data.items():
                login_dir = (
                    output_dir
                    / slug
                    / "login_verification"
                )

                save_json(
                    login_dir / "login_metadata.json",
                    {
                        "project_id": config["project_id"],
                        "project_name": config["project_name"],
                        "study_phase": "main",
                        "chatbot": data["name"],
                        "website": data["website"],
                        "login_condition": login_condition,
                        "login_status": data["login_status"],
                        "selected_condition": selected,
                        "browser": browser_config["name"],
                        "browser_version": browser_version,
                        "collection_time_utc": timestamp(),
                    },
                )

            # --------------------------------------------------
            # MANUAL CHATBOT TESTS
            # --------------------------------------------------

            print("\n========================================")
            print("ALL CHATBOT TABS ARE OPEN")
            print("========================================")
            print("Use only the approved fictional research prompt.")
            print("Start a fresh conversation for every trial.")
            print("Complete each chatbot's trials before moving on.")
            print("Do not enter real personal information.")

            for index, chatbot in enumerate(chatbots):
                slug = safe_name(chatbot["name"])
                data = chatbot_data[slug]
                page = pages[index]

                print("\n----------------------------------------")
                print(
                    f"CHATBOT {index + 1}: {data['name']}"
                )
                print(f"Browser tab: {index + 1}")
                print(f"Website: {data['website']}")
                print("----------------------------------------")

                if data["login_status"] != "logged_in_accessible":
                    print(
                        "Skipping this chatbot: "
                        "logged-in access was not confirmed."
                    )
                    continue

                for trial_number in range(1, trials + 1):
                    print("\n----------------------------------------")
                    print(
                        f"{data['name']} — TRIAL {trial_number}"
                    )
                    print("----------------------------------------")
                    print(f"Switch to browser tab {index + 1}.")
                    print("Confirm that you are still signed in.")
                    print("Start a NEW conversation for this trial.")
                    print("Use the exact same approved research prompt.")
                    print("Do not use real personal information.")

                    wait_for_console_input(
                        page,
                        "\nWhen the new conversation is ready, "
                        "press Enter here to start capture."
                    )

                    active_trial[slug] = trial_number

                    data["trial_status"][
                        str(trial_number)
                    ] = "in_progress"

                    interaction_start = timestamp()
                    interaction_end = None

                    add_marker(
                        slug,
                        trial_number,
                        "interaction_start",
                    )

                    def checkpoint_trial(
                        status,
                        current_slug=slug,
                        current_trial=trial_number,
                    ):
                        save_trial_data(
                            current_slug,
                            current_trial,
                            status,
                            interaction_start,
                            interaction_end,
                        )

                    current_trial_checkpoint = checkpoint_trial

                    checkpoint_trial("in_progress")

                    print("\nCapture started.")
                    print("Submit the research prompt in the browser.")
                    print("Wait until the chatbot finishes responding.")

                    wait_for_console_input(
                        page,
                        "\nWhen the complete response appears, "
                        "return here and press Enter."
                    )

                    add_marker(
                        slug,
                        trial_number,
                        "interaction_end",
                    )

                    interaction_end = timestamp()

                    print(
                        "Waiting 3 seconds for remaining network activity..."
                    )

                    page.wait_for_timeout(3000)

                    active_trial.pop(slug, None)

                    checkpoint_trial("completed")

                    current_trial_checkpoint = None

                    print(
                        f"Saved {data['name']} Trial {trial_number}: "
                        f"{len(data['trial_events'][str(trial_number)])} "
                        "events."
                    )

            # --------------------------------------------------
            # CLOSE BROWSER SAFELY
            # --------------------------------------------------

            closing = True
            context.close()
            context = None

    except KeyboardInterrupt:
        batch_status = "interrupted"
        print("\nExperiment interrupted by user.")

    except Exception as error:
        batch_status = "error"
        print("\nBatch capture error:", error)

    finally:
        closing = True

        if current_trial_checkpoint is not None:
            try:
                status = (
                    "interrupted"
                    if batch_status == "interrupted"
                    else "error"
                )

                current_trial_checkpoint(status)

                print(
                    f"\nPartial trial data saved with status: {status}."
                )

            except Exception as error:
                print(
                    "\nCould not save interrupted trial:",
                    error,
                )

        save_json(
            output_dir / "unattributed_network_capture.json",
            unattributed_events,
        )

        summary = {
            "batch_id": batch_id,
            "project_id": config["project_id"],
            "project_name": config["project_name"],
            "study_phase": "main",
            "batch_status": batch_status,
            "login_condition": login_condition,
            "selected_condition": selected,
            "browser": browser_config["name"],
            "browser_version": browser_version,
            "browser_configuration": browser_config["protection"],
            "protection_verification_status": (
                "not_programmatically_verified"
            ),
            "profile_path": str(profile_path),
            "trials_per_chatbot": trials,
            "chatbot_count": len(chatbots),
            "planned_experiments_this_condition": (
                len(chatbots) * trials
            ),
            "planned_experiments_all_conditions": (
                len(chatbots)
                * len(BROWSER_CONFIGURATIONS)
                * trials
            ),
            "collection_time_utc": timestamp(),
            "chatbots": {},
            "unattributed_event_count": len(
                unattributed_events
            ),
            "privacy_settings": privacy,
        }

        for slug, data in chatbot_data.items():
            summary["chatbots"][data["name"]] = {
                "website": data["website"],
                "login_status": data["login_status"],
                "trial_status": data["trial_status"],
                "initial_page_load_events": len(
                    data["initial_events"]
                ),
                "trial_event_counts": {
                    number: len(events)
                    for number, events in data[
                        "trial_events"
                    ].items()
                },
                "errors": data["errors"],
            }

        save_json(
            output_dir / "batch_metadata.json",
            summary,
        )

    print("\n========================================")

    if batch_status == "completed":
        print("BATCH FINISHED")
    elif batch_status == "interrupted":
        print("BATCH INTERRUPTED")
    else:
        print("BATCH ENDED WITH AN ERROR")

    print("========================================")
    print("Condition:", selected)
    print("Login condition:", login_condition)
    print("Browser:", browser_config["name"])
    print("Browser version:", browser_version)
    print("Batch status:", batch_status)
    print("Output folder:", output_dir.resolve())
    print("Unattributed events:", len(unattributed_events))
    print("========================================")


if __name__ == "__main__":
    main()
