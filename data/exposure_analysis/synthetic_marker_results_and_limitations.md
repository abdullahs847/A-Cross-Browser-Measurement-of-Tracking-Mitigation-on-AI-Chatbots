# Synthetic Marker Exposure: Results and Limitations

## 1. Analysis scope

This analysis examined whether exact synthetic identity and prompt markers appeared in captured outgoing POST request payloads addressed to external hostnames during the 30 logged-in chatbot experiments.

The six tested chatbots were ChatGPT, Qwen Chat, Perplexity, Manus, Genspark, and Google Gemini. Each was tested under five browser conditions, with one trial per chatbot/browser combination.

The scan excluded the known first-party chatbot hostnames and searched for seven exact synthetic markers:
- Fictional name
- Fictional email
- Synthetic student ID
- Synthetic project reference
- Prompt opening phrase
- Report request phrase
- Prevention-tips phrase

## 2. Browser-level results

| Browser condition | Experiments | Combinations with payloads | Combinations with zero payloads | Third-party payload-bearing requests | Exact-marker matches |
|---|---:|---:|---:|---:|---:|
| Chrome Baseline | 6 | 4 | 2 | 49 | 1 |
| Firefox ETP Standard | 6 | 4 | 2 | 64 | 1 |
| Firefox ETP Strict | 6 | 4 | 2 | 185 | 1 |
| Brave Shields Standard | 6 | 3 | 3 | 25 | 0 |
| Brave Shields Aggressive | 6 | 3 | 3 | 26 | 0 |
| **Total** | **30** | **18** | **12** | **349** | **3** |

The 349 figure represents captured payload-bearing requests, not 349 unique transactions or 349 disclosures of sensitive information.

## 3. Verified matching requests

Three captured requests contained one or more exact synthetic markers.

| Browser condition | Chatbot | Destination | Method | Resource type | Markers found |
|---|---|---|---|---|---:|
| Chrome Baseline | Manus | www.facebook.com/tr/ | POST | document | 2 |
| Firefox ETP Standard | Manus | www.facebook.com/tr/ | POST | beacon | 7 |
| Firefox ETP Strict | Manus | www.facebook.com/tr/ | POST | beacon | 7 |

For all three records, the captured Origin and Referer hostnames were manus.im.

The Chrome request contained the synthetic student ID and project reference. The Firefox Standard and Strict requests contained all seven tested markers, including the fictional name, fictional email, and distinctive prompt phrases.

No exact-marker matches were detected in the captured third-party POST payloads for either Brave condition.

## 4. Interpretation

The observations show that synthetic identity and prompt markers were present in three outgoing requests addressed to www.facebook.com during the Manus experiments.

The two Firefox runs contained more of the tested markers than the Chrome run. Neither Brave run produced an exact-marker match in the captured third-party POST payloads.

This is an exploratory observation, not proof that one browser caused or prevented the transmission. It is also not evidence that Facebook successfully received, retained, or processed the data.

The Origin and Referer hostnames support an association with Manus browsing activity. However, the captures do not identify the exact script, frame, or component responsible for generating the requests.

## 5. Limitations

1. **Single trial:** Each chatbot/browser combination was tested once. The results should not be treated as statistically robust or representative of repeated use.
2. **Exact-string matching:** The scan searched for exact synthetic marker strings. Encoded, transformed, fragmented, or otherwise modified values may not have been detected.
3. **POST payload scope:** This analysis did not establish whether the same information appeared in GET query parameters, request headers, other transmission channels, or traffic outside the captured interval.
4. **No-match interpretation:** A zero-match result does not prove that no data was disclosed. Some combinations had no captured third-party payload-bearing requests, and other forms of transmission may not have been detected.
5. **Browser configuration:** Browser protection settings were manually configured and were not programmatically verified by the experiment.
6. **Transmission versus receipt:** A captured outgoing request is evidence of an attempted transmission. It does not establish successful receipt, retention, processing, or use by the destination.
7. **Attribution:** Origin and Referer hostnames identify the Manus site context but do not establish the exact code or component that initiated the request.
8. **Synthetic data:** The detected values were fictional research markers, not actual personal information.

## 6. Reporting conclusion

In this dataset, exact synthetic identity and prompt markers were detected in three outgoing requests addressed to Facebook during Manus experiments under Chrome Baseline, Firefox ETP Standard, and Firefox ETP Strict. No exact-marker matches were detected in the captured third-party POST payloads under Brave Shields Standard or Aggressive.

These findings provide an initial cross-browser observation of potential third-party exposure. Further repeated trials, broader transmission inspection, and stronger verification of browser settings are needed before drawing general conclusions about browser tracking protection effectiveness.
