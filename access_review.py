"""Identify conflicting financial permissions and grants left on inactive accounts."""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("include a UTC offset on every timestamp")
    return dt.astimezone(timezone.utc)


def choice(value, *allowed):
    if value not in allowed:
        raise ValueError(f"expected one of {allowed}")
    return value


def unique(rows, *fields):
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in fields)
        if key in seen:
            raise ValueError(f"duplicate key {key}")
        seen.add(key)


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"expected columns {FIELDS}")
        rows = []
        for row in reader:
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"incomplete or extra fields near line {reader.line_num}")
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError("empty export")
        return rows


FIELDS = "user,team,status,permission,last_used".split(",")


def analyze(rows, now):
    unique(rows, "user", "permission")
    accounts = {}
    findings = []
    for r in rows:
        user = r["user"]
        status = choice(r["status"], "active", "departed", "suspended")
        profile = (r["team"], status)
        previous, grants = accounts.setdefault(user, (profile, {}))
        if previous != profile:
            raise ValueError(f"inconsistent account metadata for {user}")
        age = (now - instant(r["last_used"])).days
        if age < 0:
            raise ValueError("future usage")
        grants[r["permission"]] = age

    for user, ((team, status), grants) in sorted(accounts.items()):
        reasons = []
        if status != "active":
            reasons.append("inactive account retains access")
        if {"request", "approve"} <= grants.keys():
            reasons.append("can request and approve")
        if any(days >= 90 for days in grants.values()):
            reasons.append("unused grant for at least 90 days")
        if reasons:
            findings.append(dict(user=user, team=team, status=status,
                                 days_since_use=grants, reasons=reasons))
    return dict(accounts=len(accounts), findings=findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?")
    parser.add_argument("--as-of", type=instant, help="ISO 8601 timestamp with offset")
    parser.add_argument("--fail-on-findings", action="store_true")
    args = parser.parse_args()
    if args.csv and not args.as_of:
        parser.error("specify --as-of for your own export")
    try:
        rows = load(args.csv or Path(__file__).with_name("sample.csv"))
        result = analyze(rows, args.as_of or instant("2026-12-01T12:00:00Z"))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(args.fail_on_findings and bool(result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
