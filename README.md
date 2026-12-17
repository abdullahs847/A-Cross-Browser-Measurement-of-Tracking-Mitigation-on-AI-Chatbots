# Does Your Browser Protect Your Prompts?
## A Cross-Browser Measurement of Tracking Mitigation on AI Chatbots

**Project ID:** 32102  
**Project:** AI Chatbot Privacy Measurement  
**Study Type:** Undergraduate Cybersecurity Research

## 1. Overview

This project investigates whether browser-level tracking protections reduce the exposure of AI chatbot conversation content and synthetic user identity information to third-party services.

It compares network activity across five browser configurations while interacting with six AI chatbot platforms.

## 2. Research Question

To what extent do browser-level tracking protections mitigate the exposure of AI chatbot conversation content and user identity to third-party services across different AI chatbot platforms?

## 3. Chatbots Studied

- ChatGPT
- Qwen Chat
- Perplexity
- Manus
- Genspark
- Google Gemini

## 4. Browser Conditions

| Browser | Configuration |
|---|---|
| Chrome | Baseline |
| Firefox | Enhanced Tracking Protection – Standard |
| Firefox | Enhanced Tracking Protection – Strict |
| Brave | Shields – Standard |
| Brave | Shields – Aggressive |

## 5. Experimental Design

- All chatbot interactions were performed while logged in.
- Six chatbots were tested under five browser conditions.
- One trial was conducted for each chatbot/browser combination.
- Total: 30 interaction experiments.
- Network requests, responses, and failures were captured using Playwright.
- A standardized prompt containing fictional identity details was used.
- Captured third-party POST payloads were inspected for seven exact synthetic markers.

## 6. Key Findings

The 30 experiments generated:

- 5,127 network request events.
- 5,018 response events.
- 120 failed-request events.
- 49 explicitly recorded client-block events.

### Synthetic Marker Exposure

The third-party POST payload inspection identified three requests containing exact synthetic test-data markers.

All three requests:

- Were addressed to `www.facebook.com`.
- Occurred during Manus experiments.
- Appeared under Chrome Baseline, Firefox ETP Standard, and Firefox ETP Strict.

The Chrome request contained two markers. The two Firefox requests contained all seven tested markers.

No exact marker matches were detected in the captured third-party POST payloads under either Brave condition.

These findings are exploratory observations, not proof that Brave prevents all disclosure or that Firefox caused the observed transmissions.

See `data/exposure_analysis/synthetic_marker_results_and_limitations.md` for the detailed methodology and limitations.

## 7. Repository Structure

```text
AI-Chatbot-Privacy-Tool-GitHub/
│
├── main.py
├── analyze_dataset.py
├── generate_research_summary.py
├── setup_brave_aggressive.py
├── setup_brave_default.py
├── setup_firefox_profile.py
├── setup_firefox_strict.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── browser/
│   ├── browser_config.py
│   ├── browser_manager.py
│   └── test_browser_capture.py
│
├── experiments/
│   ├── experiment_config.json
│   └── experiment_config_before_revision.json
│
└── data/
    └── exposure_analysis/
        ├── revised_analysis/
        ├── revised_research_summary/
        ├── domain_classification_reviewed.csv
        └── synthetic_marker_results_and_limitations.md
```


The `generate_research_summary.py` script generates the final research summary using the revised analysis results and reviewed domain classifications. It saves its outputs in `data/exposure_analysis/revised_research_summary/`.

## 8. Installation

Developed for Windows using Python and Playwright.

1. Install Python 3.
2. Download or clone this repository.
3. Open PowerShell in the project directory.
4. Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```powershell
pip install -r requirements.txt
```

6. Install Playwright browsers:

```powershell
playwright install
```

## 9. Running the Project

To start the browser-based experiment:

```powershell
python main.py
```

To analyze locally available experiment captures:

```powershell
python analyze_dataset.py
```

**Important:** Raw experiment captures are intentionally excluded from this public repository. The analysis script expects compatible local experiment data under `data/raw_logs`. Reproducing the experiment also requires browser setup and authorized logged-in chatbot accounts.

## 10. Limitations

- Only six chatbot platforms were included.
- One trial was conducted per chatbot/browser combination.
- Browser protection settings were manually configured and not independently programmatically verified.
- Exact-string inspection was limited to captured third-party POST payloads.
- GET query parameters, headers, encoded or transformed values, and unobserved transmissions were outside this marker scan.
- A missing marker match does not establish that no disclosure occurred.
- An outgoing request containing a marker does not prove that the destination received, retained, or used the information.
- Hostname classification alone does not establish that sensitive information was disclosed.
- Findings are exploratory and should not be generalized to all users, browsers, or chatbot services.

## 11. Privacy and Responsible Use

This repository excludes authenticated browser profiles, raw network captures, and detailed exposure evidence files.

The experiment used fictional identity information. Anyone reproducing the experiment should use synthetic test information and accounts they are authorized to access.

Never publish browser cookies, authentication tokens, session data, personal information, or unredacted network captures.

## 12. Technologies

- Python
- Playwright
- Pandas
- NumPy
- Matplotlib
- Chrome
- Firefox
- Brave

## 13. Research Outputs

The `data/exposure_analysis/revised_research_summary/` directory contains the revised research summary, aggregate CSV files, and visualizations.

The `data/exposure_analysis/revised_analysis/` directory contains reviewed domain classifications and revised category summaries.

See `synthetic_marker_results_and_limitations.md` for further details about the synthetic-marker inspection.

---
