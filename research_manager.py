"""Course-style orchestration, adapted to a bounded healthcare research task."""
import asyncio
import json
import time
from collections import deque
from datetime import datetime, timezone
from agents import Runner, RunConfig, OpenAIResponsesModel
from openai import AsyncOpenAI
from config import Settings
from schemas import Facility, Finding, ReportData, ResearchResult
from planner_agent import make_planner
from search_agent import make_searcher, cited_urls
from writer_agent import make_writer
from reports import validate_services

_RUN_TIMES = deque()
_LOCK = asyncio.Lock()
_CACHE = {}

def finding_key(f: Finding):
    return (f.ccn, f.topic, f.summary, f.source_url)

def filter_findings(findings, facilities, services, urls):
    ids = {f.ccn for f in facilities}
    return [f for f in findings if f.ccn in ids and f.topic in services and f.source_url in urls]

class ResearchManager:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.from_env()

    async def run(self, facilities: list[Facility], services: list[str], snapshot_id: str) -> ResearchResult:
        settings = self.settings
        services = validate_services(services)
        if not settings.enabled or not settings.api_key:
            raise ValueError("AI research is disabled. Public-record comparison remains available without a key.")
        if not 1 <= len(facilities) <= 2 or len({f.ccn for f in facilities}) != len(facilities):
            raise ValueError("Choose one or two distinct facilities for deeper research")
        key = (snapshot_id, tuple(sorted(f.ccn for f in facilities)), tuple(sorted(services)))
        cached = _CACHE.get(key)
        if cached and time.monotonic() - cached[0] < 86400:
            result = cached[1].model_copy(deep=True)
            result.warnings.append("Cached research reused; no new model calls. Usage below belongs to the original run.")
            return result
        if _LOCK.locked():
            raise ValueError("Another research run is active. Please try later.")
        async with _LOCK:
            now = time.monotonic()
            while _RUN_TIMES and now - _RUN_TIMES[0] > 3600:
                _RUN_TIMES.popleft()
            if len(_RUN_TIMES) >= 3:
                raise ValueError("This demo's shared limit of three research runs per hour has been reached.")
            _RUN_TIMES.append(now)
            async with asyncio.timeout(settings.timeout_seconds):
                result = await self._execute(facilities, services)
            if len(_CACHE) >= 24:
                _CACHE.pop(next(iter(_CACHE)))
            _CACHE[key] = (time.monotonic(), result)
            return result

    async def _execute(self, facilities, services):
        settings = self.settings
        usage = {"model_requests": 0, "input_tokens": 0, "output_tokens": 0}
        warnings = []
        config = RunConfig(tracing_disabled=True, trace_include_sensitive_data=False)
        context = json.dumps({"facilities": [f.model_dump() for f in facilities], "topics": services})
        async with AsyncOpenAI(api_key=settings.api_key, base_url=settings.base_url, timeout=50, max_retries=0) as client:
            model = OpenAIResponsesModel(model=settings.model, openai_client=client)

            async def call(agent, message, turns=1):
                result = await Runner.run(agent, message, max_turns=turns, run_config=config)
                u = result.context_wrapper.usage
                usage["model_requests"] += u.requests
                usage["input_tokens"] += u.input_tokens
                usage["output_tokens"] += u.output_tokens
                return result

            plan = (await call(make_planner(model), context)).final_output
            evidence, urls = [], set()
            # Sequential bounded search avoids bursts and preserves per-run cost limits.
            for item in plan.searches[:len(facilities)]:
                try:
                    result = await call(make_searcher(model), context + "\nSearch: " + item.query[:500], turns=2)
                    found_urls = cited_urls(result)
                    accepted = filter_findings(result.final_output.findings, facilities, services, found_urls)
                    evidence.extend(accepted)
                    urls.update(found_urls)
                    if len(accepted) != len(result.final_output.findings):
                        warnings.append("Some findings were excluded because their facility, topic, or citation was outside the validated evidence.")
                except Exception:
                    warnings.append("A search failed or exceeded its limit. No findings from that search were used.")
            unique = {finding_key(f): f for f in evidence}
            if unique:
                proposed = (await call(make_writer(model), json.dumps([f.model_dump() for f in unique.values()]))).final_output
                # The writer cannot manufacture or alter a claim, even with a valid URL.
                final = [f for f in proposed.findings if finding_key(f) in unique]
                if len(final) != len(proposed.findings):
                    warnings.append("Writer changes not present in the search evidence were rejected.")
            else:
                final = []
                warnings.append("No admissible service evidence was collected. Use the verification checklist.")
        return ResearchResult(report=ReportData(findings=final), source_urls=sorted(urls),
                              warnings=list(dict.fromkeys(warnings)), **usage)
