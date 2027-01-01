# Portland Rehab Research Assistant

## User workflow
Visitors select Multnomah, Washington, or Clackamas county and coordinator-defined service topics. They compare public CMS provider records without model calls, optionally request deeper AI research when the operator enables it, read progress and results on the page, and download Markdown reports. No account or email required. No free-text patient input or uploads.

## Business problem
Help discharge coordinators prepare an evidence-backed first-pass facility research brief. Reduce information-gathering effort, not promise placements or improved clinical outcomes. Scope: Medicare-certified skilled nursing facilities in Oregon's Portland tri-county area. Exclude outpatient therapy, inpatient rehab hospitals, and memory care.

## Data and evidence
Use real public CMS provider records only; no synthetic facilities or patient data. Show exact source URL, dataset processing date, and retrieval timestamp. Download CMS's current nursing-home archive; retain the regional subset. Do not call retrieved data live availability. Display all matched records alphabetically without ranking; user can choose specific facilities for bounded AI follow-up. Service selections are research questions, never assumed capabilities.

Deeper research retains course planner/search/writer boundaries. Only CMS-listed selected facilities may appear in structured results. Preserve URL citations from the search tool; reject report citations not returned by it. Findings are AI-extracted claims for human verification, not certified facts. Oregon licensing is a verification resource until automated lookup is implemented. Separate advertised services, documented evidence, and unknowns. No automated bed, insurance, eligibility, clinical suitability, or treatment decisions.

## Cost and privacy
No paid hosting subscription or external messages. Public-data mode works without an API key. AI is disabled by default and requires explicit operator configuration with a separate server-side key. Limit two searches, model output caps, run time, concurrency, and request rate. Disable tracing and response storage. Do not log input or report text. No email integration. The app, reports, and public README display "Made by Jae Mwangi" and no platform branding.

## Delivery
Separate self-contained repository with README, license attribution, environment example, exact dependencies, local-run and GitHub steps, tests, and a real-data example report. GitHub publication is distinct from live hosting. No claim that paid API research is free or fully tested without a live run.
