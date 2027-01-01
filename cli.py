"""Public-data CLI. Refresh is explicit; reports never need a model key."""
import argparse
from pathlib import Path
from config import COUNTIES, SERVICES
from data_sources import load_snapshot, refresh_snapshot, select_facilities
from reports import render_report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download the current official CMS archive")
    parser.add_argument("--county", choices=COUNTIES, default="Multnomah")
    parser.add_argument("--output", type=Path, default=Path("reports/brief.md"))
    args = parser.parse_args()
    snapshot = refresh_snapshot() if args.refresh else load_snapshot()
    text = render_report(snapshot, select_facilities(snapshot, args.county), [SERVICES[0]])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    print(f"Saved {args.output}; CMS snapshot contains {len(snapshot.facilities)} regional records.")

if __name__ == "__main__":
    main()
