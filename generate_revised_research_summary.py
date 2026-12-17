from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path("data/analysis")
OUTPUT = Path("data/exposure_analysis/revised_research_summary")
OUTPUT.mkdir(parents=True, exist_ok=True)

REQUIRED = [
    "consolidated_condition_results.csv",
    "chatbot_condition_comparison_final.csv",
    "category_percentage_summary.csv",
    "chatbot_overall_summary.csv",
    "explicit_blocked_requests.csv",
    "failed_request_details.csv",
    "perplexity_static_script_diagnostic.csv",
]

for filename in REQUIRED:
    if not (BASE / filename).exists():
        raise FileNotFoundError(f"Missing required file: {filename}")

def load(filename):
    return pd.read_csv(BASE / filename)

# Load finalized analysis data
conditions = load("consolidated_condition_results.csv")
chatbots = load("chatbot_condition_comparison_final.csv")
categories = pd.read_csv(
    Path("data/exposure_analysis/revised_analysis/revised_category_percentage_summary.csv")
)
chatbot_overall = load("chatbot_overall_summary.csv")
blocked = load("explicit_blocked_requests.csv")
failures = load("failed_request_details.csv")
perplexity = load("perplexity_static_script_diagnostic.csv")

# 1. Save consolidated condition summary
conditions.to_csv(
    OUTPUT / "browser_condition_summary.csv", index=False
)

# 2. Save chatbot comparison
chatbots.to_csv(
    OUTPUT / "chatbot_condition_summary.csv", index=False
)

# 3. Category comparison table
category_pivot = categories.pivot_table(
    index="broad_category",
    columns="condition",
    values="percentage",
    aggfunc="sum",
    fill_value=0
)
category_pivot.to_csv(OUTPUT / "category_comparison.csv")

# 4. Failure reason summary
failure_summary = (
    failures.groupby("failure_reason")
    .size()
    .reset_index(name="failure_event_count")
    .sort_values("failure_event_count", ascending=False)
)
failure_summary.to_csv(
    OUTPUT / "failure_reason_summary.csv", index=False
)

# 5. Explicit client-block summary
blocked_summary = (
    blocked.groupby(["condition", "domain"], as_index=False)
    ["blocked_event_count"].sum()
    .sort_values("blocked_event_count", ascending=False)
)
blocked_summary.to_csv(
    OUTPUT / "blocked_event_summary.csv", index=False
)

# 6. Plot: requests and responses by browser condition
fig, ax = plt.subplots(figsize=(11, 6))
x = range(len(conditions))
width = 0.36

ax.bar(
    [i - width / 2 for i in x],
    conditions["network_requests"],
    width,
    label="Network requests"
)
ax.bar(
    [i + width / 2 for i in x],
    conditions["responses"],
    width,
    label="Responses"
)

ax.set_xticks(list(x))
ax.set_xticklabels(conditions["condition"], rotation=20, ha="right")
ax.set_ylabel("Event count")
ax.set_title("Network Requests and Responses by Browser Condition")
ax.legend()
fig.tight_layout()
fig.savefig(OUTPUT / "browser_network_comparison.png", dpi=200)
plt.close(fig)

# 7. Plot: category distribution
category_plot = categories.pivot_table(
    index="condition",
    columns="broad_category",
    values="percentage",
    aggfunc="sum",
    fill_value=0
)

ax = category_plot.plot(
    kind="bar",
    stacked=True,
    figsize=(12, 7)
)
ax.set_ylabel("Share of network requests (%)")
ax.set_xlabel("Browser condition")
ax.set_title("Network Request Category Distribution")
ax.legend(
    title="Category",
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)
plt.xticks(rotation=20, ha="right")
plt.tight_layout()
plt.savefig(OUTPUT / "category_distribution_comparison.png", dpi=200)
plt.close()

# 8. Plot: overall chatbot request volume
chatbot_plot = chatbot_overall.sort_values(
    "total_requests", ascending=True
)

fig, ax = plt.subplots(figsize=(10, 6))
ax.barh(chatbot_plot["chatbot"], chatbot_plot["total_requests"])
ax.set_xlabel("Total network requests across five conditions")
ax.set_title("Overall Network Request Volume by Chatbot")
fig.tight_layout()
fig.savefig(OUTPUT / "chatbot_request_comparison.png", dpi=200)
plt.close(fig)

# 9. Plot: explicit client-block events
blocked_plot = blocked_summary.copy()
blocked_plot["label"] = (
    blocked_plot["domain"] + " (" + blocked_plot["condition"] + ")"
)
blocked_plot = blocked_plot.sort_values("blocked_event_count")

fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(blocked_plot["label"], blocked_plot["blocked_event_count"])
ax.set_xlabel("Explicit client-block events")
ax.set_title("Explicit Client-Side Block Events by Domain and Condition")
fig.tight_layout()
fig.savefig(OUTPUT / "explicit_block_events_comparison.png", dpi=200)
plt.close(fig)

# 10. Plot: failure reasons
failure_plot = failure_summary.sort_values("failure_event_count")

fig, ax = plt.subplots(figsize=(10, 6))
ax.barh(
    failure_plot["failure_reason"],
    failure_plot["failure_event_count"]
)
ax.set_xlabel("Observed failure events")
ax.set_title("Network Failure Events by Recorded Reason")
fig.tight_layout()
fig.savefig(OUTPUT / "failure_reason_comparison.png", dpi=200)
plt.close(fig)

# 11. Plot: Perplexity static scripts
fig, ax = plt.subplots(figsize=(10, 6))
ax.bar(
    perplexity["condition"],
    perplexity["script_requests"]
)
ax.set_ylabel("Script requests")
ax.set_title("Perplexity Static Script Requests by Browser Condition")
plt.xticks(rotation=20, ha="right")
fig.tight_layout()
fig.savefig(OUTPUT / "perplexity_static_script_comparison.png", dpi=200)
plt.close(fig)

# 12. Generate written research summary
total_requests = int(conditions["network_requests"].sum())
total_responses = int(conditions["responses"].sum())
total_failures = int(conditions["failed_events"].sum())
total_blocked = int(conditions["explicit_client_block_events"].sum())

highest = conditions.loc[conditions["network_requests"].idxmax()]
lowest = conditions.loc[conditions["network_requests"].idxmin()]
largest_chatbot = chatbot_overall.loc[
    chatbot_overall["total_requests"].idxmax()
]

report = f"""# AI Chatbot Privacy Measurement
## Consolidated Research Summary

### Dataset overview

- Browser conditions: {len(conditions)}
- Completed chatbot interaction experiments: {int(conditions['completed_experiments'].sum())}
- Total network requests: {total_requests:,}
- Total responses: {total_responses:,}
- Recorded failed-request events: {total_failures:,}
- Explicit client-block events: {total_blocked:,}

### Browser condition observations

- Highest request volume: {highest['condition']} ({int(highest['network_requests']):,} requests).
- Lowest request volume: {lowest['condition']} ({int(lowest['network_requests']):,} requests).

### Chatbot observation

- Highest overall request volume: {largest_chatbot['chatbot']} ({int(largest_chatbot['total_requests']):,} requests across five conditions).

### Important interpretation notes

1. Request and response counts represent recorded network events.
2. Failed-request events are not necessarily unique failed transactions because request IDs were not preserved.
3. Explicit client-block events are a separate measure and must not be combined with all failure events.
4. An explicit client-block event does not identify which browser component or filter list caused it.
5. Hostname-based analytics and advertising classification is not equivalent to payload inspection.
6. CDN and static-resource requests should not be interpreted as tracking requests.
7. Perplexity static-script differences are descriptive observations. Their cause has not been established.
8. Browser protection settings were manually configured but not programmatically verified.
9. Each chatbot/browser combination has one interaction trial, limiting generalizability.
10. These results describe observed network activity, not the complete privacy practices of each chatbot.

### Generated outputs

See the accompanying CSV tables and PNG graphs in this directory.
"""

(OUTPUT / "research_summary.md").write_text(
    report, encoding="utf-8"
)

print("\nResearch summary generated successfully.")
print(f"Output directory: {OUTPUT.resolve()}")
print("\nGenerated files:")

for file in sorted(OUTPUT.iterdir()):
    print(f" - {file.name}")

