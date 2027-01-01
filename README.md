# Portland Rehab Research Assistant

**Made by Jae Mwangi**

A modular research workflow that helps discharge coordinators prepare first-pass briefs on Medicare-certified skilled nursing facilities in Multnomah, Washington, and Clackamas counties, Oregon.

Research support, not placement or clinical decision-making. The care team determines the required setting. No live bed availability, insurance guarantees, treatment advice, patient records, or autonomous referrals.

## Business problem

Oregon's 2024 [Hospital Discharge Task Force report](https://www.oregonlegislature.gov/lpro/Publications/Joint%20Task%20Force%20on%20Hospital%20Discharge%20Challenges%20-%20Report%20and%20Recommendations%20%282024%29.pdf) identified information and coordination gaps across hospitals, case managers, and post-acute providers. This prototype targets information gathering, not underlying capacity, coverage, or workforce shortages.

## Visitor workflow

1. Select a county and service topics. Do not enter patient identifiers.
2. Leave the facility selection empty for all county records, or select named facilities.
3. Click **Prepare research brief**. Public-data mode makes no model calls.
4. Read the dated facility comparison and verification checklist, then download Markdown.
5. If the operator enables AI, select one or two facilities and opt into deeper research. Visitors do not provide API keys.

Service selections are research questions, not assumed capabilities or clinical matches. Facilities appear alphabetically, not as a quality ranking.

## Features and limits

| Capability | Status |
| --- | --- |
| Real CMS snapshot, county selection, comparison, checklist | Implemented, no model key needed |
| On-page results and Markdown downloads | Implemented |
| Explicit refresh from the official current CMS ZIP | Implemented |
| Planner -> web search -> evidence gate -> writer | Implemented; requires operator key and live-provider validation |
| Citation provenance and facility-ID checks | Implemented; these do not establish claim truth |
| Oregon license/inspection lookup | Manual directory link only |
| Live capacity, clinical matching, booking, EHR | Not implemented |

There are 49 real Medicare-certified facilities in the bundled snapshot. Its CMS processing date is November 1, 2026; its retrieval timestamp is recorded in `data/providers.json`. These dates mean different things. No synthetic facilities or patient data are included. Listing does not establish short-stay admissions or service availability.

No live AI run has been claimed as tested. This is not a production clinical system and has not undergone a HIPAA compliance assessment.

## Run locally

Python 3.12 recommended. From the project folder:

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Open http://localhost:3000. On Windows use `Copy-Item .env.example .env` instead of `cp` if needed.

Public-data mode requires no model subscription. `.gitignore` excludes `.env`, environments, private folders, local reports, and PDFs. Never put patient details or private documents in this repository. Inspect staged files before pushing.

```bash
python cli.py --county Multnomah --output reports/brief.md
python cli.py --refresh --county Washington --output reports/washington.md
pytest -q
```

Refresh validates the regional extract before replacing the snapshot. If it fails, the previous dated snapshot remains. Commit a successful refresh to update the repository's bundled data.

## Optional AI research

Set these locally in `.env` or as server-side secrets:

```dotenv
RESEARCH_ENABLED=true
RESEARCH_API_KEY=your-own-provider-key
RESEARCH_MODEL=gpt-5.4-mini
RESEARCH_BASE_URL=https://api.openai.com/v1
```

The configurable model name is preserved from the course. Check your provider's model availability and prices. This uses the OpenAI Responses API and hosted web search, which may incur charges. Arbitrary chat-compatible endpoints or local models may not support hosted search. No actual credentials are included.

The planner creates at most two queries. Search findings must reference selected facility IDs, requested topics, and source URLs actually returned by the hosted search. The writer can only retain exact findings. Failed searches and missing evidence are disclosed. Source provenance is not proof of factual correctness; inspect sources and contact facilities.

Cost controls include two-facility limits, short output caps, two hosted tool calls per search response, a 150-second run timeout, no automatic provider retries or emails, disabled tracing/response storage, one active run, and three runs per hour shared by the process. Identical successful results are cached in memory for 24 hours. Limits reset on restart and are not distributed across replicas. These are not dollar-denominated spending caps. Hosted search and reasoning can be billed even if a run fails. There is no 1,000-total-token guarantee.

Keep AI disabled on an unrestricted public deployment until access controls and provider budget controls are configured. A server-side key is not visible to visitors, but an open endpoint can still generate charges.

## Sources

- [CMS provider dataset](https://data.cms.gov/provider-data/dataset/4pq5-n9py)
- [Official current nursing-home ZIP](https://data.cms.gov/provider-data/sites/default/files/dataset-archives/current/theme/theme_nursing-homes_current.zip)
- [Oregon licensed-care directory](https://ltclicensing.oregon.gov/), manual verification only

Only actual Medicare-certified Oregon tri-county records are extracted. Provenance includes the archive member, processing dates, and retrieval timestamp. No estimates of available beds are calculated.

## Modules

| Module | Responsibility |
| --- | --- |
| `config.py`, `schemas.py` | Scope, settings, handoff contracts |
| `data_sources.py` | CMS ingestion and geography filtering |
| `planner_agent.py` | Narrow query planning |
| `search_agent.py` | Web evidence and actual source URLs |
| `writer_agent.py` | Evidence-only selection |
| `research_manager.py` | Orchestration, validation, limits, cache |
| `reports.py` | Comparison and verification checklist |
| `app.py`, `cli.py` | Browser and command-line interfaces |

## GitHub and hosting

GitHub stores code. A repository alone does not run this Python server; GitHub Pages cannot execute server-side Gradio/Python.

For an ordinary standalone local copy and an empty GitHub repository:

```bash
git init
git add .
git diff --cached --stat
git status
# Confirm no secrets or personal files are staged.
git commit -m "Add Portland rehab research prototype"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

If using a managed project workspace, use its GitHub connection workflow instead of replacing its remote. Review privately before choosing public visibility for LinkedIn.

A recorded demo and repository are enough for an initial portfolio post. Live hosting is separate. Verify current free-tier conditions before selecting a host. The optional Dockerfile does not imply free hosting. Containers use `HOST=0.0.0.0`, `PORT=3000`, and `/health`. AI stays disabled unless deliberately funded and protected.

## Evaluation

Tests use actual CMS records and isolate external model calls. They cover scope, county selection, schema validation, source gates, writer integrity, controlled topics, no-key behavior, HTTP routes, and report/download behavior. They do not validate live model accuracy or clinical suitability.

Before claiming time savings, compare manual and assisted research on the same real facilities. Measure time, accurate fields, citation support, and unresolved questions. Do not claim patient outcomes or shorter hospital stays without a real study.

## Course attribution

Adapted from [Ed Donner's modular agentic AI course research pattern](https://github.com/Jae15/agents/tree/main/2_openai/deep_research), MIT License, copyright 2025 Ed Donner. Custom work includes the Oregon scope, real CMS grounding, constrained intake, evidence gates, cost controls, downloads, and tests. No affiliation with CMS, Oregon agencies, care providers, or former employers is implied. See `LICENSE`.
