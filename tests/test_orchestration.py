"""Isolate the external SDK boundary while executing real workflow code."""
import asyncio
from types import SimpleNamespace
import pytest
from data_sources import load_snapshot
from schemas import Finding, SearchFindings, WebSearchItem, WebSearchPlan, ReportData
from config import Settings
from research_manager import ResearchManager


def sdk_result(output, source=None):
    items = []
    if source:
        class Item:
            def model_dump(self):
                return {"type": "web_search_call", "action": {"sources": [{"url": source}]}}
        items = [Item()]
    return SimpleNamespace(final_output=output, raw_responses=[SimpleNamespace(output=items)],
                           context_wrapper=SimpleNamespace(usage=SimpleNamespace(requests=1, input_tokens=10, output_tokens=5)))

@pytest.mark.parametrize("alter_writer", [False, True])
def test_complete_flow_and_writer_integrity(monkeypatch, alter_writer):
    snapshot = load_snapshot()
    facility = snapshot.facilities[0]
    evidence = Finding(ccn=facility.ccn, topic="Physical therapy", summary=facility.name, source_url=snapshot.source_url)
    calls = []
    async def fake_run(agent, message, **kwargs):
        calls.append(agent.name)
        if "planner" in agent.name:
            return sdk_result(WebSearchPlan(searches=[WebSearchItem(query=facility.name, reason="Find the supplied provider")]))
        if "searcher" in agent.name:
            return sdk_result(SearchFindings(findings=[evidence]), snapshot.source_url)
        final = evidence.model_copy(update={"summary": "changed text"}) if alter_writer else evidence
        return sdk_result(ReportData(findings=[final]))
    monkeypatch.setattr("research_manager.Runner.run", fake_run)
    manager = ResearchManager(Settings(enabled=True, api_key="unused-unit-test-key"))
    result = asyncio.run(manager._execute([facility], ["Physical therapy"]))
    assert calls == ["Rehab research planner", "Rehab evidence searcher", "Rehab brief writer"]
    assert result.model_requests == 3
    assert result.report.findings == ([] if alter_writer else [evidence])
    if alter_writer:
        assert any("rejected" in warning for warning in result.warnings)


def test_failed_search_is_disclosed_and_writer_skipped(monkeypatch):
    snapshot = load_snapshot()
    facility = snapshot.facilities[0]
    async def fake_run(agent, message, **kwargs):
        if "planner" in agent.name:
            return sdk_result(WebSearchPlan(searches=[WebSearchItem(query=facility.name, reason="Research")]))
        if "searcher" in agent.name:
            raise RuntimeError("External provider unavailable")
        pytest.fail("Writer should not run without admissible evidence")
    monkeypatch.setattr("research_manager.Runner.run", fake_run)
    result = asyncio.run(ResearchManager(Settings(enabled=True, api_key="unused-unit-test-key"))._execute([facility], ["Physical therapy"]))
    assert result.report.findings == []
    assert any("failed" in warning for warning in result.warnings)


def test_no_more_than_two_facilities():
    snapshot = load_snapshot()
    manager = ResearchManager(Settings(enabled=True, api_key="unused-unit-test-key"))
    with pytest.raises(ValueError, match="one or two"):
        asyncio.run(manager.run(snapshot.facilities[:3], ["Physical therapy"], snapshot.retrieved_at))
