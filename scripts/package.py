"""Validate generated artifacts and prepare the challenge uploads."""

import argparse
import csv
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from evaluation.main import AuditDataset, evaluate
from reports import csv_record, usage_report, verdict
from trace_integrity import verify_shared_inputs

ARTIFACT_LIMIT = 50_000_000


def validate_output(run, dataset):
    def read(path):
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            return reader.fieldnames, list(reader)

    input_bytes = (run / "output.csv").read_bytes()
    if b"\r" in input_bytes:
        raise ValueError("CSV contains carriage returns")
    header, rows = read(run / "output.csv")
    official_header, _ = read(dataset / "output.csv")
    _, requests = read(dataset / "marketing_requests.csv")
    expected_ids = [row["case_id"] for row in requests]
    if header != official_header or [row["case_id"] for row in rows] != expected_ids or len(set(expected_ids)) != 500:
        raise ValueError("Scored output does not match the official schema and case IDs")
    for row in rows:
        for column in header:
            if column.endswith("_json"):
                value = json.loads(row[column])
                if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
                    raise ValueError(f"Invalid {column} in {row['case_id']}")
    with (run / "evaluation/scored_traces.jsonl").open(encoding="utf-8") as traces:
        records = [json.loads(line) for line in traces]
    if [record["plan"]["case_id"] for record in records] != expected_ids:
        raise ValueError("Trace case IDs differ from the scored output")
    verify_shared_inputs(records)
    audit = AuditDataset(dataset)
    verdicts = (run / "evaluation/evaluation.md").read_text(encoding="utf-8")
    if verdicts.count("### case_") != len(requests):
        raise ValueError("The number of verdicts does not match the number of requests")
    usage = (run / "evaluation/usage_report.md").read_text(encoding="utf-8")
    visual_rows = [line for line in usage.splitlines() if line.startswith("| Apple Vision · ")]
    if len(visual_rows) != 3:
        raise ValueError("An incomplete Vision usage report cannot be packaged")
    observations = len({(name, frame["seconds"]) for record in records
                        for name, frames in record["evidence"]["media"].items() for frame in frames})
    if usage != usage_report(records, observations, False):
        raise ValueError("Recorded calls and usage report differ")
    for request, row, record in zip(requests, rows, records, strict=True):
        case = request["case_id"]
        expected = {k: str(v) for k, v in csv_record(record["plan"]).items()}
        if row != expected or request != record["request"]:
            raise ValueError(f"{case} differs between the original input, traces and CSV")
        checks = evaluate(request, record["evidence"], record["plan"], audit)
        if checks != record["checks"] or not all(checks.values()):
            raise ValueError(f"{case} requires re-evaluation or correction")
        if verdicts.count(verdict(record)) != 1:
            raise ValueError(f"Missing or duplicated verdict for {case}")
    if len(input_bytes) > ARTIFACT_LIMIT:
        raise ValueError("output.csv exceeds the upload size limit")


def make_zip(destination, files):
    with TemporaryDirectory(dir=destination.parent) as staging:
        temporary = Path(staging) / destination.name
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            for path, member in files:
                archive.write(path, member)
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise ValueError("Generated archive failed integrity check")
        if temporary.stat().st_size > ARTIFACT_LIMIT:
            raise ValueError(f"{destination.name} exceeds the upload size limit")
        temporary.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "runs")
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--reviewed-traces", type=Path, help="Directory containing reviewed exports of closed sessions")
    parser.add_argument("--reviewed-log", type=Path, help="A privacy-reviewed copy of the complete development log")
    args = parser.parse_args()
    if args.reviewed_log and not args.reviewed_traces:
        parser.error("--reviewed-log accompanies --reviewed-traces")
    args.destination.mkdir(parents=True, exist_ok=True)
    validate_output(args.run, args.dataset)

    source = [ROOT / "requirements.txt", ROOT / "code/methods.md", *sorted(
        path for path in (ROOT / "code").rglob("*")
        if path.is_file() and path.suffix in {".py", ".swift"}
    ), ROOT / "tests/check_evaluator.py", ROOT / "review/check_budgets.py",
        *(ROOT / "dashboard" / name for name in ("index.html", "styles.css", "dashboard.js", "server.py")),
        *sorted((ROOT / "tests").glob("test_*.py"))]
    generated = [args.run / "evaluation" / filename for filename in (
        "evaluation.md", "usage_report.md", "scored_traces.jsonl",
    )]
    with TemporaryDirectory(dir=args.destination) as staging:
        # Only the public case viewer belongs in the archive. The repository's
        # research notes and links to the private review process stay behind.
        readme = Path(staging) / "README.md"
        text = (ROOT / "README.md").read_text(encoding="utf-8").partition("<!-- checkout-only -->")[0]
        readme.write_text(text.rstrip() + "\n", encoding="utf-8")
        make_zip(args.destination / "code.zip", [
            (readme, readme.name),
            *((path, path.relative_to(ROOT)) for path in source),
            *((path, path.relative_to(args.run)) for path in generated),
        ])
    output = (args.run / "output.csv").read_bytes()
    with TemporaryDirectory(dir=args.destination) as directory:
        temporary = Path(directory) / "output.csv"
        temporary.write_bytes(output)
        temporary.replace(args.destination / "output.csv")
    if args.reviewed_traces:
        files = sorted(path for path in args.reviewed_traces.rglob("*") if path.is_file())
        if not files:
            raise ValueError("Provide at least one reviewed coding-agent export")
        if any(path.is_symlink() or len(path.relative_to(args.reviewed_traces).parts) < 2 or
               path.name in {"auth.json", "config.toml", ".env", ".DS_Store"} for path in files):
            raise ValueError("Provide regular, reviewed exports in tool-specific directories only")
        trace_zip = args.destination / "agent-trace.zip"
        make_zip(trace_zip, [(path, Path("agent-trace") / path.relative_to(args.reviewed_traces))
                             for path in files])
        make_zip(args.destination / "chat_transcript.zip", [
            (args.reviewed_log or args.destination / "log.txt", "log.txt"), (trace_zip, "agent-trace.zip"),
        ])


if __name__ == "__main__":
    main()
