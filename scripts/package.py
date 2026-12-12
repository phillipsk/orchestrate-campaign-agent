"""Validate generated artifacts and prepare the challenge uploads."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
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
    if not all(all(record["checks"].values()) for record in records):
        raise ValueError("The scored run contains local evaluation failures")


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
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    validate_output(args.run, args.dataset)

    source = [ROOT / "README.md", *sorted(
        path for path in (ROOT / "code").rglob("*")
        if path.is_file() and path.suffix in {".py", ".swift"}
    )]
    generated = [args.run / "evaluation" / filename for filename in (
        "evaluation.md", "usage_report.md", "scored_traces.jsonl",
    )]
    make_zip(args.destination / "code.zip", [
        *((path, path.relative_to(ROOT)) for path in source),
        *((path, path.relative_to(args.run)) for path in generated),
    ])
    output = (args.run / "output.csv").read_bytes()
    if len(output) > ARTIFACT_LIMIT:
        raise ValueError("output.csv exceeds the upload size limit")
    (args.destination / "output.csv").write_bytes(output)
    if args.reviewed_traces:
        files = sorted(path for path in args.reviewed_traces.rglob("*") if path.is_file())
        if not files:
            raise ValueError("Provide at least one reviewed coding-agent export")
        trace_zip = args.destination / "agent-trace.zip"
        make_zip(trace_zip, [(path, path.relative_to(args.reviewed_traces)) for path in files])
        make_zip(args.destination / "chat_transcript.zip", [
            (args.destination / "log.txt", "log.txt"), (trace_zip, "agent-trace.zip"),
        ])


if __name__ == "__main__":
    main()
