"""Build a self-contained scenario explorer from a validated snapshot."""

from collections import Counter, defaultdict
import argparse
import csv
import io
import json
from datetime import timedelta
from html import escape
from pathlib import Path
from random import Random

from access_review import FIELDS, analyze, instant, load

ROOT = Path(__file__).resolve().parent
NOW = instant("2026-12-01T12:00Z")
COLOR = "#087c68"
LIGHT = "#63e6c8"
RED = "#df605f"
GOLD = "#e69a39"
GRID = "#e5ebf3"


def label(x, y, text, anchor="start"):
    value = "".join(c for c in str(text) if c.isprintable())
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(value)}</text>'


def rect(x, y, w, h, color, title=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{color}">'
            f'<title>{escape(str(title))}</title></rect>')


def finish(setting, score, metrics, rows, chart):
    rows.sort(key=lambda r: (r[0], r[1][0]))
    svg = ('<svg viewBox="0 0 720 224" role="img" aria-label="' +
           META["chartTitle"] + '">' + "".join(chart) + '</svg>')
    return dict(label=setting, score=score, metrics=metrics, rows=rows, svg=svg)


def build(rows, now, demo=False):
    analyze(rows, now)  # Enforce the same input contract as the CLI.
    runs = scenarios(rows, now)
    source = "Synthetic" if demo else "Local CSV"
    return dict(**META, color=COLOR, light=LIGHT, runs=runs,
                origin=f"{source}   /   {now:%d %b %Y · %H:%M UTC}")


def render(model):
    payload = json.dumps(model, separators=(",", ":")).replace("<", "\\u003c")
    return (ROOT / "template.html").read_text(encoding="utf-8").replace("__MODEL__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path)
    parser.add_argument("--as-of", type=instant)
    parser.add_argument("--format", choices=("html", "json", "csv"), default="html")
    args = parser.parse_args()
    if bool(args.csv) != bool(args.as_of):
        parser.error("supply a CSV and --as-of together or omit both")
    if args.csv and args.format == "csv":
        parser.error("CSV generation is for the demo only")
    try:
        rows = load(args.csv) if args.csv else sample()
        if args.format == "csv":
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            print(buf.getvalue(), end="")
            return
        model = build(rows, args.as_of or NOW, not args.csv)
        if args.format == "json":
            print(json.dumps({**model, "runs": [
                {k: v for k, v in r.items() if k != "svg"} for r in model["runs"]
            ]}, indent=2))
        else:
            print(render(model))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


META = {
    "title": "Identity exposure",
    "subtitle": "Find unusual privileges within teams and separate stale grants from conflicting duties.",
    "chartTitle": "Team × policy matrix",
    "caption": "Counts by rule · darker cells indicate a larger share of the team",
    "control": "Dormancy threshold",
    "explain": "Review a grant when its last use reaches the selected age. Peer rarity and conflicting permissions stay fixed.",
    "comparison": "Compared with 90 days. A user with three flags counts once.",
    "unit": "identities",
    "notes": "Top eight teams by total rule hits. Peer rarity requires five other accounts. Validate business need before revoking access.",
    "base": 2,
    "headers": [
        "Identity",
        "Team",
        "Grants",
        "Stale",
        "Rare"
    ],
    "states": [
        "Priority",
        "Review",
        "Clear"
    ],
    "brand": "Access Review"
}


def sample():
    rng = Random(412)
    data = []
    teams = ["Billing", "Support", "Finance", "Platform", "Data", "Payments", "Sales", "Research"]
    for i in range(320):
        team = teams[i % len(teams)]
        grants = {"read", ["approve", "tickets", "request", "deploy",
                           "query", "settle", "export", "notebook"][i % 8]}
        if i % 7 == 0:
            grants.add("admin")
        if i % 11 == 0:
            grants.update(["request", "approve"])
        if i % 13 == 0:
            grants.add("export")
        for grant in sorted(grants):
            age = rng.randrange(7, 165) if grant == "admin" or rng.random() < .2 else rng.randrange(30)
            data.append(dict(user=f"ID-{i+1000}", team=team, permission=grant,
                             status="departed" if i % 29 == 0 else "active",
                             last_used=(NOW-timedelta(days=age)).isoformat()))
    return data


def scenarios(rows, now):
    profiles, grants, peers = {}, defaultdict(dict), defaultdict(set)
    for r in rows:
        u = r["user"]
        profiles[u] = r["team"], r["status"]
        grants[u][r["permission"]] = (now-instant(r["last_used"])).days
        peers[r["team"]].add(u)
    frequency = Counter((profiles[u][0], p) for u in grants for p in grants[u])
    rare = defaultdict(list)
    for u, (team, status) in profiles.items():
        others = len(peers[team])-1
        if others >= 5:
            for permission in grants[u]:
                count = frequency[team, permission]-1
                if count / others < .15:
                    rare[u].append(permission)
    runs = []
    for limit in (30, 60, 90, 120, 150):
        records, matrix = [], defaultdict(lambda: [0]*4)
        for u, (team, status) in profiles.items():
            stale = sorted(p for p, age in grants[u].items() if age >= limit)
            conflict = {"request", "approve"} <= grants[u].keys()
            flags = [status != "active", conflict, bool(stale), bool(rare[u])]
            for j, flag in enumerate(flags):
                matrix[team][j] += flag
            rank = 0 if any(flags[:2]) else 1 if any(flags) else 2
            records.append((rank, [u, team, len(grants[u]), len(stale), len(rare[u])],
                            dict(status=status, grant_age_days=grants[u], conflict=conflict,
                                 rare=sorted(rare[u]), stale=stale, other_users=len(peers[team])-1)))
        chart = []
        for j, heading in enumerate(["Inactive", "Dual control", "Dormant", "Rare"]):
            chart.append(label(215+j*138, 17, heading, "middle"))
        for i, team in enumerate(sorted(matrix, key=lambda k: (-sum(matrix[k]), k))[:8]):
            y = 27 + i*24
            chart.append(label(3, y+15, team[:17]))
            for j, count in enumerate(matrix[team]):
                x = 150+j*138
                share = count/len(peers[team])
                color = ["#edf3f5", "#cceee6", "#8cdecb", "#52ccb3", "#2cb197"][min(4, int(share*10)+bool(count))]
                chart.extend([rect(x, y, 130, 21, color, f"{count} of {len(peers[team])}"),
                              label(x+65, y+15, count, "middle")])
        totals = [sum(m[j] for m in matrix.values()) for j in range(4)]
        n = sum(r[0] < 2 for r in records)
        runs.append(finish(f"{limit}d", n, [
            ("Identities", len(grants), f"{len(rows)} effective grants"),
            ("Review queue", n, "Distinct identities flagged"),
            ("Dual control", totals[1], "Request and approve"),
            ("Rare access", totals[3], "Below 15% of other peers")], records, chart))
    return runs


if __name__ == "__main__":
    main()
