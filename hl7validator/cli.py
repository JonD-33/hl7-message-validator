"""Command line: validate one or more .hl7 files (or folders of them)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .validator import validate


def _collect(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            files.extend(sorted(p.rglob("*.hl7")))
        else:
            files.append(p)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hl7-validate", description="Validate HL7 v2 messages.")
    parser.add_argument("paths", nargs="+", help=".hl7 files or folders")
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)

    files = _collect(args.paths)
    if not files:
        print("no .hl7 files found", file=sys.stderr)
        return 2

    results, failed = [], 0
    for path in files:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            print(f"cannot read {path}: {exc}", file=sys.stderr)
            return 2
        report = validate(text)
        ok = report.is_valid and not (args.strict and report.warnings)
        failed += not ok
        results.append((path, report, ok))

    if args.json:
        print(json.dumps([{"file": str(p), **r.to_dict()} for p, r, _ in results], indent=2))
    else:
        for path, report, ok in results:
            status = "PASS" if ok else "FAIL"
            print(f"{status}  {path}  {report.message_type or '?'}  "
                  f"({len(report.errors)} errors, {len(report.warnings)} warnings)")
            for issue in report.issues:
                print(f"      {issue}")
        print(f"\n{len(files) - failed} of {len(files)} messages passed")
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
