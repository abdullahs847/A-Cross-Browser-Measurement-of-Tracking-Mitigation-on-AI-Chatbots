# AI Chatbot Privacy Measurement
## Consolidated Research Summary

### Dataset overview

- Browser conditions: 5
- Completed chatbot interaction experiments: 30
- Total network requests: 5,127
- Total responses: 5,018
- Recorded failed-request events: 120
- Explicit client-block events: 49

### Browser condition observations

- Highest request volume: ETP Strict (1,298 requests).
- Lowest request volume: Shields Aggressive (761 requests).

### Chatbot observation

- Highest overall request volume: genspark (2,799 requests across five conditions).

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


### Synthetic test-data exposure analysis

A separate inspection examined captured third-party POST request payloads for
seven exact synthetic markers from the standardized experimental prompt:
fictional name, email, student ID, project reference, prompt opening, report
request, and prevention phrase.

- Third-party POST requests containing payloads: 349.
- Requests containing at least one exact synthetic marker: 3.
- Destination of all three matching requests: `www.facebook.com`.
- Associated chatbot in all three cases: Manus.

#### Browser-condition observations

| Browser condition | Matching requests | Exact markers detected |
|---|---:|---|
| Chrome Baseline | 1 | Student ID, project reference |
| Firefox ETP Standard | 1 | All seven markers |
| Firefox ETP Strict | 1 | All seven markers |
| Brave Shields Standard | 0 | No exact matches detected |
| Brave Shields Aggressive | 0 | No exact matches detected |

The three matching requests had `manus.im` as their Referer and Origin
hostnames, supporting their association with Manus site context. This does
not establish the precise initiating component or prove that the destination
received, retained, or used the transmitted values.

#### Exposure-analysis limitations

1. The scan searched for exact strings in captured third-party POST payloads.
2. It did not comprehensively inspect GET query parameters, headers, encoded
   or transformed values, or transmissions outside the captured data.
3. A zero-match result does not prove that no information was disclosed.
4. The experiment used synthetic test data, not real personal information.
5. Only one trial was conducted per chatbot/browser combination.
6. Browser protection settings were manually configured and not
   programmatically verified.
7. The observations do not establish that a particular browser setting
   caused or prevented a transmission.

These findings provide evidence of observed outgoing requests containing
synthetic test data in three Manus experiments. They suggest that browser
conditions differed in the captured transmissions during this single trial,
but do not establish that Brave prevents all third-party disclosure or that
Firefox ETP caused the observed transmissions.

### Generated outputs

See the accompanying CSV tables and PNG graphs in this directory.
