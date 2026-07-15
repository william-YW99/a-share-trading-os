import json
from datetime import datetime
from pathlib import Path


def write_outputs(base_dir, payload, report=None):
    journal_dir = Path(base_dir) / "journal"
    output_dir = Path(base_dir) / "output"
    journal_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)
    log_path = journal_dir / "log.json"
    state_path = journal_dir / "state.json"
    report_md_path = output_dir / "daily_report.md"
    report_html_path = output_dir / "daily_report.html"

    existing = []
    if log_path.exists():
        try:
            existing = json.loads(log_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = []

    record = {
        "time": datetime.now().isoformat(timespec="seconds"),
        **payload,
    }
    existing.append(record)
    log_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    state_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    if report:
        report_md_path.write_text(report["md"], encoding="utf-8")
        report_html_path.write_text(report["html"], encoding="utf-8")
    return {
        "log": str(log_path),
        "state": str(state_path),
        "report_md": str(report_md_path),
        "report_html": str(report_html_path),
    }
