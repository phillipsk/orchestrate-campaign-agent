"""Locate possible privacy issues in reviewed copies, without printing or modifying their contents."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re


PATTERNS = {
    "personal path": r"(?:/Users/|/home/|[A-Za-z]:[\\/]+Users[\\/]+)[\w.-]+",
    "email address": r"\b[\w.+-]+@[\w.-]+\.\w{2,}\b",
    "account or credential": (r"\b(?:gh[pousr]_|github_pat_|hf_|sk-)[a-zA-Z0-9_-]{12,}|"
                              r"\b(?:bearer|cookie|api[_-]?key|password|access[_-]?token|client[_-]?secret)"
                              r"[\s:=]+[^\s,]{8,}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY"),
    "browser or app inventory": r"providerTabId|lastUsedDate|extensionInstanceId|[\"']browsers[\"']\s*:",
    "embedded media": r"data:(?:image|audio|video)/|[A-Za-z0-9+/]{1024,}",
    "private commentary": r"personal (?:characteristics|details|information)|private (?:details|data)",
}
CHECKS = {name: re.compile(pattern, re.I) for name, pattern in PATTERNS.items()}


def check(path):
    if path.suffix.lower() not in {".jsonl", ".json", ".txt", ".md"}:
        yield 0, "inspect attachment manually"
        return
    with path.open(encoding="utf-8", errors="replace") as handle:
        for index, line in enumerate(handle, 1):
            if path.suffix.lower() == ".jsonl":
                try:
                    json.loads(line)
                except (ValueError, RecursionError):
                    yield index, "invalid JSONL record"
            for name, pattern in CHECKS.items():
                if pattern.search(line):
                    yield index, name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("copies", type=Path, help="Staged challenge-only exports, or the development log")
    args = parser.parse_args()
    root = args.copies
    if not root.exists() or root.is_symlink():
        parser.error("Choose an existing local copy")
    paths = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    if not paths:
        parser.error("No staged files found")
    totals = Counter()
    for path in paths:
        label = path.name if root.is_file() else str(path.relative_to(root))
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            parser.error("Review regular files in the staging area only")
        for line, reason in check(path):
            print(f"{label} line {line} · {reason}")
            totals[reason] += 1
    print(f"{len(paths)} files checked, {sum(totals.values())} flags. Review context and attachments manually.")


if __name__ == "__main__":
    main()
