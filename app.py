"""Run with python app.py. No API calls occur at startup."""
import asyncio
import os
import tempfile
from pathlib import Path
from collections.abc import AsyncIterator
import gradio as gr
from gradio.themes import Base
import uvicorn
from fastapi import FastAPI
from config import COUNTIES, SERVICES, Settings
from data_sources import load_snapshot, select_facilities
from reports import NOTICE, render_report, validate_services
from research_manager import ResearchManager

CSS = """
body, .gradio-container {background:#f7f8f8!important;font-family:Arial,sans-serif!important;}
.gradio-container {max-width:1280px!important;margin:auto;}
h1 {font-size:28px!important;letter-spacing:-.6px;}
#notice {background:#fffbeb;border:1px solid #e8dfba;border-radius:8px;padding:12px;}
#report {background:white;border:1px solid #dde3e5;border-radius:8px;padding:22px;}
footer {display:none!important;}
"""
DOWNLOADS = Path(tempfile.mkdtemp(prefix="rehab-reports-"))


def facility_choices(county):
    return [(f"{f.name} ({f.ccn})", f.ccn) for f in select_facilities(load_snapshot(), county)]


def change_county(county):
    return gr.Dropdown(choices=facility_choices(county), value=[])


async def run(county, services, selected, deep) -> AsyncIterator[tuple]:
    yield "Preparing the public-record brief...", gr.skip(), None
    try:
        snapshot = load_snapshot()
        services = validate_services(services)
        facilities = select_facilities(snapshot, county, selected if selected else None)
        if not facilities:
            raise ValueError("No facilities found for this selection")
        text = render_report(snapshot, facilities, services)
        path = save_download(text)
        yield "Public records loaded. Service capabilities still require verification.", text, str(path)
        if deep:
            if not selected or len(selected) > 2:
                raise ValueError("Select one or two named facilities before running deeper research")
            yield "Planning queries, searching sources, then preparing the brief. API/search charges may apply.", text, str(path)
            result = await ResearchManager().run(facilities, services, snapshot.retrieved_at)
            text = render_report(snapshot, facilities, services, result)
            path = save_download(text)
            yield "Research finished. Review the evidence and remaining verification questions.", text, str(path)
    except ValueError as exc:
        yield str(exc), gr.skip(), gr.skip()
    except (asyncio.TimeoutError, TimeoutError):
        yield "Research timed out. The public-record brief remains available; partial API usage may be billed.", gr.skip(), gr.skip()
    except Exception:
        yield "Research could not finish. Check server configuration and retry later. No unsupported report was substituted.", gr.skip(), gr.skip()


def save_download(text):
    # Downloads expire on process restart; no user profile or query is saved.
    for old in sorted(DOWNLOADS.glob("*.md"), key=lambda p: p.stat().st_mtime)[:-19]:
        old.unlink(missing_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", prefix="rehab-brief-", dir=DOWNLOADS, delete=False, encoding="utf-8") as f:
        f.write(text)
        return Path(f.name)


def build_ui():
    settings = Settings.from_env()
    snapshot = load_snapshot()
    with gr.Blocks(title="Portland Rehab Research Assistant") as ui:
        gr.Markdown("# Portland Rehab Research Assistant\nA source-backed research brief for discharge coordinators. Portland metro, Oregon.")
        gr.Markdown(NOTICE + " **Do not enter patient identifiers.**", elem_id="notice")
        with gr.Row():
            county = gr.Dropdown(choices=list(COUNTIES), value=COUNTIES[0], label="Oregon county")
            services = gr.CheckboxGroup(choices=list(SERVICES), value=[SERVICES[0]], label="Service topics to verify, not clinical recommendations")
        selected = gr.Dropdown(choices=facility_choices(COUNTIES[0]), multiselect=True, label="Facilities: leave empty for all public records; select up to two for AI research")
        deep = gr.Checkbox(value=False, interactive=settings.enabled and bool(settings.api_key), label="Run deeper AI research (operator-funded API/search charges)")
        button = gr.Button("Prepare research brief", variant="primary")
        status = gr.Markdown("Public-record mode: no model cost. AI " + ("enabled with shared usage limits." if settings.enabled and settings.api_key else "disabled until the operator configures a key."))
        report = gr.Markdown("Choose a county and service topics, then prepare a brief.", elem_id="report", sanitize_html=True)
        download = gr.File(label="Download Markdown brief", interactive=False)
        gr.Markdown(f"**Real CMS snapshot:** {len(snapshot.facilities)} regional records. Retrieved {snapshot.retrieved_at[:10]}. Dataset dates are shown in every report. No live capacity data. Oregon licensing requires manual verification.")
        gr.Markdown("**Made by Jae Mwangi**", elem_id="creator-credit")
        county.change(change_county, county, selected, queue=False)
        button.click(run, [county, services, selected, deep], [status, report, download], concurrency_limit=1)
    return ui

api = FastAPI(title="Portland Rehab Research Assistant")

@api.get("/health")
def health():
    snapshot = load_snapshot()
    return {"status": "ok", "records": len(snapshot.facilities), "retrieved_at": snapshot.retrieved_at, "ai_enabled": Settings.from_env().enabled and bool(Settings.from_env().api_key)}

@api.get("/manus-routes.json")
def routes():
    return {"routes": [{"path": "/", "title": "Rehab research brief", "entry": True, "noindex": True}]}

app = gr.mount_gradio_app(api, build_ui(), path="/", css=CSS, theme=Base(primary_hue="teal"), allowed_paths=[str(DOWNLOADS)])

if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "3000")))
