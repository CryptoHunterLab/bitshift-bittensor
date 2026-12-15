import argparse
import json
from pathlib import Path
from .scanner import scan
from .report import html_report

def main():
    ap=argparse.ArgumentParser(description="BitShift: offline Bittensor v11 migration scanner")
    ap.add_argument("source",type=Path)
    ap.add_argument("--json",dest="json_output",type=Path)
    ap.add_argument("--html",dest="html_output",type=Path)
    ap.add_argument("--fail-on",choices=["critical","high","medium"])
    args=ap.parse_args()
    if not args.source.exists():ap.error("source does not exist")
    if args.source.is_symlink():ap.error("source symlink is not accepted")
    for path, suffix in [(args.json_output,".json"),(args.html_output,".html")]:
        if path:
            if path.suffix.lower()!=suffix:ap.error(f"report must have {suffix} extension")
            if path.exists() or path.is_symlink():ap.error("report destination already exists; choose a new filename")
    if args.json_output and args.html_output and args.json_output.resolve()==args.html_output.resolve():ap.error("choose distinct report paths")
    report=scan(args.source)
    if args.json_output:
        with args.json_output.open("x",encoding="utf-8") as f:f.write(json.dumps(report,indent=2)+"\n")
    if args.html_output:
        with args.html_output.open("x",encoding="utf-8") as f:f.write(html_report(report))
    print(json.dumps({"files_scanned":report["files_scanned"],"summary":report["summary"],"skipped":report["skipped"]},indent=2))
    ranks=["critical","high","medium"]
    return 2 if args.fail_on and any(report["summary"][s] for s in ranks[:ranks.index(args.fail_on)+1]) else 0
if __name__=="__main__":raise SystemExit(main())
