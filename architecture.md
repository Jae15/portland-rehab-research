# Architecture

Python 3.12, OpenAI Agents SDK, Gradio mounted on FastAPI, HTTPX, Pydantic, pytest. No database or paid infrastructure. Modules: config.py, schemas.py, data_sources.py, planner_agent.py, search_agent.py, writer_agent.py, research_manager.py, reports.py, app.py, cli.py. Course inspiration: https://github.com/Jae15/agents/tree/main/2_openai/deep_research, MIT copyright Ed Donner. No email or push integration.

Data: official current CMS ZIP -> schema validation -> Medicare-certified Oregon tri-county subset -> JSON snapshot with provenance. Refresh errors leave the prior dated snapshot intact. Public reports are deterministic. Service topics are verification questions, not matches. AI operates on at most two chosen real facilities. Actual search response citations are required; writer findings must exactly match retained search findings. This validates provenance, not claim truth. Oregon licensing remains a manual verification resource.

Dedicated server-side RESEARCH_API_KEY, AI off by default, no platform credentials. No model calls during import/startup/tests. Process-local single-run lock, hourly limit, bounded search and output, timeout, and 24-hour cache suit a small demo, not multi-replica production. Tests use real CMS records and isolate external provider calls.

## Evidence-brief design

Selected reference C: compact title, scope notice, county/service controls, status, readable comparison report, verification questions, download. Off-white background, slate text, teal actions, system fonts, thin borders, no animation or decorative imagery. Preserve Gradio instead of rewriting the frontend. Do not reproduce the mockup's invented providers, ratings, match percentages, or completeness claims. Creator credit: Made by Jae Mwangi. No platform branding in the public interface or documentation.

FastAPI serves health and platform-required route-discovery metadata; Gradio mounts at /. PORT defaults to 3000. HOST defaults to localhost for local use and is set to 0.0.0.0 in managed preview/containers. Public HTML is sanitized. Temporary report downloads are excluded from Git. No PHI, authentication, EHR integration, autonomous contact, clinical matching, or production compliance claim.
