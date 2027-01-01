"""Download real CMS data. No generated providers, no hidden live-data claims."""
import csv
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import httpx
from config import CMS_ARCHIVE, CMS_PAGE, COUNTIES
from schemas import Facility, Snapshot

SNAPSHOT_PATH = Path(__file__).parent / "data" / "providers.json"
REQUIRED = {"CMS Certification Number (CCN)", "Provider Name", "Provider Address", "City/Town", "State", "County/Parish", "Telephone Number", "Provider Type", "Processing Date"}

def parse_csv(text: str) -> list[Facility]:
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    missing = REQUIRED - set(reader.fieldnames or [])
    if missing:
        raise ValueError("CMS schema changed; missing columns: " + ", ".join(sorted(missing)))
    records = []
    for row in reader:
        county = row["County/Parish"].strip().title()
        if row["State"].strip() != "OR" or county not in COUNTIES:
            continue
        if "Medicare" not in row["Provider Type"]:
            continue
        records.append(Facility(
            ccn=row["CMS Certification Number (CCN)"].strip().zfill(6),
            name=row["Provider Name"].strip(), address=row["Provider Address"].strip(),
            city=row["City/Town"].strip(), county=county, state="OR",
            phone=row["Telephone Number"].strip(), provider_type=row["Provider Type"].strip(),
            processing_date=row["Processing Date"].strip(),
        ))
    if not records or len({r.ccn for r in records}) != len(records):
        raise ValueError("CMS regional extract is empty or contains duplicate facility IDs")
    return sorted(records, key=lambda r: (r.county, r.name))

def snapshot_from_archive(content: bytes) -> Snapshot:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        candidates = [n for n in archive.namelist() if "NH_ProviderInfo_" in n and n.lower().endswith(".csv")]
        if len(candidates) != 1:
            raise ValueError("Expected one provider-information CSV in the CMS archive")
        member = candidates[0]
        info = archive.getinfo(member)
        if info.file_size > 60_000_000:
            raise ValueError("CMS CSV exceeded the extraction size limit")
        providers = parse_csv(archive.read(member).decode("utf-8-sig"))
    return Snapshot(source_url=CMS_PAGE, archive_url=CMS_ARCHIVE,
                    archive_member=member, retrieved_at=datetime.now(timezone.utc).isoformat(),
                    facilities=providers)

def refresh_snapshot(path: Path = SNAPSHOT_PATH) -> Snapshot:
    with httpx.Client(timeout=90, follow_redirects=True) as client:
        with client.stream("GET", CMS_ARCHIVE) as response:
            response.raise_for_status()
            chunks, size = [], 0
            for chunk in response.iter_bytes():
                size += len(chunk)
                if size > 100_000_000:
                    raise ValueError("CMS archive exceeded the download size limit")
                chunks.append(chunk)
    snapshot = snapshot_from_archive(b"".join(chunks))
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(snapshot.model_dump_json(indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    return snapshot

def load_snapshot(path: Path = SNAPSHOT_PATH) -> Snapshot:
    return Snapshot.model_validate_json(path.read_text(encoding="utf-8"))

def select_facilities(snapshot: Snapshot, county: str, ccns: list[str] | None = None) -> list[Facility]:
    if county not in COUNTIES:
        raise ValueError("Choose one of the three supported Oregon counties")
    records = [f for f in snapshot.facilities if f.county == county]
    if ccns is not None:
        wanted = set(ccns)
        records = [f for f in records if f.ccn in wanted]
        if {f.ccn for f in records} != wanted:
            raise ValueError("A selected facility does not belong to the selected county")
    return sorted(records, key=lambda f: f.name)
