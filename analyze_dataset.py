from pathlib import Path
import json
import csv
from collections import Counter
from urllib.parse import urlsplit
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent
RAW_ROOT = PROJECT_ROOT / "data" / "raw_logs"
OUTPUT_ROOT = PROJECT_ROOT / "data" / "analysis"

CONDITIONS = {
    "chrome_baseline_20261217_020503_819996": {
        "browser": "Chrome",
        "configuration": "Baseline",
    },
    "firefox_standard_20261217_022929_767554": {
        "browser": "Firefox",
        "configuration": "ETP Standard",
    },
    "firefox_strict_20261217_024121_470567": {
        "browser": "Firefox",
        "configuration": "ETP Strict",
    },
    "brave_default_20261217_031017_039022": {
        "browser": "Brave",
        "configuration": "Shields Standard",
    },
    "brave_aggressive_20261217_032125_535248": {
        "browser": "Brave",
        "configuration": "Shields Aggressive",
    },
}

NETWORK_EVENTS = {"request", "response", "request_failed"}


def read_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def parse_timestamp(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def get_host(url):
    try:
        return (urlsplit(url).hostname or "").lower()
    except Exception:
        return ""


def write_csv(filename, rows):
    if not rows:
        return

    path = OUTPUT_ROOT / filename
    fieldnames = list(rows[0].keys())

    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def analyse_capture(path, folder, phase, condition):
    events = read_json(path)

    counts = Counter()
    statuses = Counter()
    resource_types = Counter()
    domains = Counter()

    for event in events:
        kind = event.get("event")

        if kind not in NETWORK_EVENTS:
            continue

        counts[kind] += 1

        if kind == "request":
            resource_types[event.get("resource_type") or "unknown"] += 1

        if kind == "response":
            statuses[str(event.get("status", "unknown"))] += 1

        host = get_host(event.get("url", ""))
        if host:
            domains[host] += 1

    relative = path.relative_to(RAW_ROOT)
    chatbot = relative.parts[1]

    metadata_path = path.parent / "experiment_metadata.json"
    metadata = read_json(metadata_path) if metadata_path.exists() else {}

    start = parse_timestamp(metadata.get("interaction_start_utc"))
    end = parse_timestamp(metadata.get("interaction_end_utc"))

    strict_counts = Counter()

    if phase == "interaction" and start and end:
        for event in events:
            if event.get("event") not in NETWORK_EVENTS:
                continue

            event_time = parse_timestamp(event.get("timestamp"))
            if event_time and start <= event_time <= end:
                strict_counts[event["event"]] += 1

    summary = {
        "condition": condition,
        "browser": CONDITIONS[folder]["browser"],
        "configuration": CONDITIONS[folder]["configuration"],
        "chatbot": chatbot,
        "phase": phase,
        "network_requests": counts["request"],
        "responses": counts["response"],
        "failed_requests": counts["request_failed"],
        "http_2xx": sum(
            count for status, count in statuses.items()
            if status.isdigit() and 200 <= int(status) < 300
        ),
        "http_3xx": sum(
            count for status, count in statuses.items()
            if status.isdigit() and 300 <= int(status) < 400
        ),
        "http_4xx": sum(
            count for status, count in statuses.items()
            if status.isdigit() and 400 <= int(status) < 500
        ),
        "http_5xx": sum(
            count for status, count in statuses.items()
            if status.isdigit() and 500 <= int(status) < 600
        ),
        "unique_domains": len(domains),
        "request_response_difference": (
            counts["request"] - counts["response"] - counts["request_failed"]
        ),
        "strict_requests": strict_counts["request"] if phase == "interaction" else "",
        "strict_responses": strict_counts["response"] if phase == "interaction" else "",
        "strict_failures": strict_counts["request_failed"] if phase == "interaction" else "",
        "login_status": metadata.get("login_status", ""),
        "interaction_status": metadata.get("interaction_status", ""),
        "capture_error": metadata.get("capture_error", ""),
    }

    domain_rows = [
        {
            "condition": condition,
            "browser": CONDITIONS[folder]["browser"],
            "configuration": CONDITIONS[folder]["configuration"],
            "chatbot": chatbot,
            "phase": phase,
            "domain": domain,
            "event_count": count,
        }
        for domain, count in domains.items()
    ]

    resource_rows = [
        {
            "condition": condition,
            "browser": CONDITIONS[folder]["browser"],
            "configuration": CONDITIONS[folder]["configuration"],
            "chatbot": chatbot,
            "phase": phase,
            "resource_type": resource,
            "request_count": count,
        }
        for resource, count in resource_types.items()
    ]

    status_rows = [
        {
            "condition": condition,
            "browser": CONDITIONS[folder]["browser"],
            "configuration": CONDITIONS[folder]["configuration"],
            "chatbot": chatbot,
            "phase": phase,
            "http_status": status,
            "response_count": count,
        }
        for status, count in statuses.items()
    ]

    return summary, domain_rows, resource_rows, status_rows


def main():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    summaries = []
    all_domains = []
    all_resources = []
    all_statuses = []

    for folder, condition_info in CONDITIONS.items():
        root = RAW_ROOT / folder

        if not root.exists():
            raise FileNotFoundError(f"Missing dataset folder: {root}")

        for chatbot_dir in sorted(root.iterdir()):
            if not chatbot_dir.is_dir():
                continue

            initial_path = chatbot_dir / "initial_page_load" / "network_capture.json"
            interaction_path = chatbot_dir / "trial_1" / "network_capture.json"

            for path, phase in [
                (initial_path, "initial_page_load"),
                (interaction_path, "interaction"),
            ]:
                if not path.exists():
                    raise FileNotFoundError(f"Missing capture: {path}")

                summary, domains, resources, statuses = analyse_capture(
                    path, folder, phase, condition_info["configuration"]
                )

                summaries.append(summary)
                all_domains.extend(domains)
                all_resources.extend(resources)
                all_statuses.extend(statuses)

    write_csv("capture_summary.csv", summaries)
    write_csv("domain_counts.csv", all_domains)
    write_csv("resource_type_counts.csv", all_resources)
    write_csv("http_status_counts.csv", all_statuses)

    print("Analysis completed.")
    print("Capture files analysed:", len(summaries))
    print("Interaction captures:", sum(r["phase"] == "interaction" for r in summaries))
    print("Initial-load captures:", sum(r["phase"] == "initial_page_load" for r in summaries))
    print("Output directory:", OUTPUT_ROOT)
    print("Generated files:")
    for name in [
        "capture_summary.csv",
        "domain_counts.csv",
        "resource_type_counts.csv",
        "http_status_counts.csv",
    ]:
        print(" -", name)


if __name__ == "__main__":
    main()
