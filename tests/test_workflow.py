"""Tests use the real, committed CMS extract; external model calls are not made."""
import asyncio
import csv
import io
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from config import COUNTIES, Settings
from data_sources import load_snapshot, select_facilities, parse_csv, REQUIRED
from reports import render_report, safe_url, validate_services
from research_manager import ResearchManager, filter_findings, finding_key
from schemas import Finding, ReportData, WebSearchPlan
from search_agent import cited_urls

@pytest.fixture
def snapshot():
    return load_snapshot()

def test_real_snapshot_scope(snapshot):
    assert snapshot.facilities
    assert all(f.state == "OR" and f.county in COUNTIES for f in snapshot.facilities)
    assert all("Medicare" in f.provider_type for f in snapshot.facilities)
    assert len({f.ccn for f in snapshot.facilities}) == len(snapshot.facilities)
    assert snapshot.source_url == "https://data.cms.gov/provider-data/dataset/4pq5-n9py"
    assert "NH_ProviderInfo_" in snapshot.archive_member

@pytest.mark.parametrize("county", COUNTIES)
def test_county_filter(snapshot, county):
    facilities = select_facilities(snapshot, county)
    assert facilities and all(f.county == county for f in facilities)
    assert [f.name for f in facilities] == sorted(f.name for f in facilities)

def test_wrong_county_and_unknown_id(snapshot):
    with pytest.raises(ValueError):
        select_facilities(snapshot, "Clark")
    other = select_facilities(snapshot, "Washington")[0]
    with pytest.raises(ValueError):
        select_facilities(snapshot, "Multnomah", [other.ccn])

def test_missing_columns_fail_closed():
    with pytest.raises(ValueError, match="schema changed"):
        parse_csv("State,Provider Name\n")

def test_actual_data_roundtrip(snapshot):
    # Reconstruct a source-shaped CSV from actual records, not fictional examples.
    columns = sorted(REQUIRED)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=columns)
    writer.writeheader()
    f = snapshot.facilities[0]
    writer.writerow(dict(zip(
        ["CMS Certification Number (CCN)", "Provider Name", "Provider Address", "City/Town", "State", "County/Parish", "Telephone Number", "Provider Type", "Processing Date"],
        [f.ccn, f.name, f.address, f.city, f.state, f.county, f.phone, f.provider_type, f.processing_date])))
    assert parse_csv(stream.getvalue()) == [f]

def test_public_report_is_honest(snapshot):
    facilities = select_facilities(snapshot, "Multnomah")
    report = render_report(snapshot, facilities, ["Physical therapy"])
    assert facilities[0].name.replace("&", "&amp;") in report
    assert snapshot.retrieved_at in report
    assert "not a ranking" in report
    assert "Not researched in public-record mode" in report
    assert "not confirmation" in report
    assert "Oregon licensing records are linked for manual review" in report
    assert "CMS provider dataset" in report

@pytest.mark.parametrize("services", [[], ["Diagnose injury"], ["Physical therapy", "Unknown"]])
def test_only_controlled_topics(services):
    with pytest.raises(ValueError):
        validate_services(services)

@pytest.mark.parametrize("url", ["javascript:alert(1)", "http://example.org", "https://user:password@example.org"])
def test_unsafe_source_links_rejected(url):
    with pytest.raises(ValueError):
        safe_url(url)

def test_evidence_gate_uses_actual_facility_and_source(snapshot):
    f = snapshot.facilities[0]
    finding = Finding(ccn=f.ccn, topic="Physical therapy", summary=f.name, source_url=snapshot.source_url)
    # The string is an existing provider name, not a fabricated service claim.
    assert filter_findings([finding], [f], ["Physical therapy"], {snapshot.source_url}) == [finding]
    assert filter_findings([finding], [f], ["Physical therapy"], set()) == []
    assert filter_findings([finding], [f], ["Wound care"], {snapshot.source_url}) == []
    assert finding_key(finding)[0] == f.ccn

def test_plan_search_count_bounded():
    with pytest.raises(ValueError):
        WebSearchPlan(searches=[])

def test_disabled_ai_never_calls_provider(snapshot):
    with pytest.raises(ValueError, match="disabled"):
        asyncio.run(ResearchManager(Settings()).run(snapshot.facilities[:1], ["Physical therapy"], snapshot.retrieved_at))

def test_citation_extraction_reads_only_sdk_sources(snapshot):
    class Output:
        def model_dump(self):
            return {"type": "web_search_call", "action": {"sources": [{"url": snapshot.source_url}]}}
    # SDK response envelope is a test double; underlying URL is real.
    result = SimpleNamespace(raw_responses=[SimpleNamespace(output=[Output()])])
    assert cited_urls(result) == {snapshot.source_url}


def test_http_and_download_workflow():
    from app import app, run
    with TestClient(app) as client:
        assert client.get("/health").json()["records"] > 0
        assert client.get("/manus-routes.json").json()["routes"][0]["path"] == "/"
        assert client.get("/").status_code == 200
    async def execute():
        return [item async for item in run("Multnomah", ["Physical therapy"], [], False)]
    updates = asyncio.run(execute())
    assert "Public records loaded" in updates[-1][0]
    path = Path(updates[-1][2])
    assert path.exists()
    assert path.read_text() == updates[-1][1]
