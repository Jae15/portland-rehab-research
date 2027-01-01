"""Deterministic rendering keeps AI findings separate from official records."""
import html
from datetime import date, datetime
from urllib.parse import urlsplit
from config import SERVICES, OREGON_DIRECTORY
from schemas import Snapshot, Facility, ResearchResult

NOTICE = "Research aid only. No clinical recommendations, live bed availability, or coverage guarantees. A clinician/care team determines the required setting."

def safe(text: str) -> str:
    value = html.escape(str(text), quote=True)
    for char in ("\\", "`", "*", "_", "[", "]"):
        value = value.replace(char, "\\" + char)
    return value.replace("|", "&#124;").replace("\n", " ")

def safe_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("Only public HTTPS source links are allowed")
    return url.replace("(", "%28").replace(")", "%29").replace("<", "%3C").replace(">", "%3E")

def validate_services(services: list[str]) -> list[str]:
    if not services or any(s not in SERVICES for s in services):
        raise ValueError("Select at least one supported service topic")
    return list(dict.fromkeys(services))

def render_report(snapshot: Snapshot, facilities: list[Facility], services: list[str], research: ResearchResult | None = None) -> str:
    services = validate_services(services)
    today = date.today()
    dates = sorted({f.processing_date for f in facilities})
    lines = ["# Portland rehab research brief", "", NOTICE, "",
             f"**Requested service topics:** {', '.join(map(safe, services))}. These are questions to investigate, not facility matches.",
             f"**CMS processing dates:** {', '.join(dates) or 'No records'}. **Retrieved:** {safe(snapshot.retrieved_at)}.",
             f"[CMS provider dataset]({safe_url(snapshot.source_url)}) | [Oregon licensing verification]({OREGON_DIRECTORY})", ""]
    if dates and any((today - datetime.strptime(d, "%Y-%m-%d").date()).days > 60 for d in dates):
        lines += ["> This CMS snapshot is over 60 days old. Refresh it and verify current facility details before use.", ""]
    lines += [f"## Public records ({len(facilities)} facilities)", "Alphabetical order, not a ranking. Listing does not confirm short-stay admissions or any requested service.", "",
              "| Facility / CMS ID | Location | Phone | CMS provider type |",
              "| --- | --- | --- | --- |"]
    for f in facilities:
        lines.append(f"| {safe(f.name)} / {f.ccn} | {safe(f.address)}, {safe(f.city)}, {f.county} | {safe(f.phone)} | {safe(f.provider_type)} |")
    lines += ["", "CMS provider type is not confirmation of an individual's insurance network or benefits.", ""]
    if research:
        lines += ["## AI-extracted source findings", "These summaries require human verification. Citation checks establish source provenance, not factual correctness.", ""]
        for f in facilities:
            lines += [f"### {safe(f.name)}"]
            for topic in services:
                findings = [x for x in research.report.findings if x.ccn == f.ccn and x.topic == topic]
                if findings:
                    lines += [f"- **{safe(topic)}:** {safe(x.summary)} [Source]({safe_url(x.source_url)})" for x in findings]
                else:
                    lines.append(f"- **{safe(topic)}:** Not established by this run. Ask admissions directly.")
        if research.warnings:
            lines += ["", "**Run limitations:** " + "; ".join(map(safe, research.warnings))]
        lines += ["", f"**SDK usage:** {research.model_requests} model requests; {research.input_tokens} input tokens; {research.output_tokens} output tokens. Hosted search may incur additional charges."]
    else:
        lines += ["## Service evidence", "Not researched in public-record mode. No service capability, availability, or placement suitability has been inferred."]
    lines += ["", "## Facility-call checklist"]
    lines += [f"- [ ] Confirm {safe(topic)} availability, staffing, and referral requirements." for topic in services]
    lines += ["- [ ] Check current admission availability and whether short-term rehab is offered.",
              "- [ ] Confirm the specific insurance network, authorization requirements, and expected costs.",
              "- [ ] Verify the current Oregon license and relevant inspection/regulatory records.",
              "- [ ] Ask for the admissions contact and secure referral channel. Do not send patient details through this app.",
              "", "## Information still requiring verification", "Live capacity, service frequency, coverage, costs, current license status, and clinical suitability. Oregon licensing records are linked for manual review, not automatically checked in this version."]
    lines += ["", "---", "Made by Jae Mwangi"]
    return "\n".join(lines) + "\n"
