# Access Review

Identify conflicting financial permissions and grants left on inactive accounts.

![Accounts by review reason. Synthetic data from the included CSV.](preview.svg)

**Identity governance** · Python 3.11+ · Standard library · Offline

## What the sample reveals

The finance account **u1** used both grants recently. A dormancy check alone would miss its ability to request and approve the same payment. **u2** needs an offboarding check first, even though its export grant is also stale.

| Account | Request | Approve | Export | Read | Admin |
| --- | :---: | :---: | :---: | :---: | :---: |
| u1 | Recent | Recent | | | |
| u2 | | | Stale | | |
| u3 | | | | Recent | |
| u4 | | | | | Stale |

The matrix shows grant usage. Account status is checked separately, so a recently used grant on a departed account still triggers review.

## Run it locally

```sh
git clone https://github.com/VinayK88/Access-Review.git
cd Access-Review
python3 access_review.py --format html > report.html
```

Open `report.html` locally. Search the queue by user, decision or evidence, expand individual findings and open **Full summary** for the underlying metrics. Filtering leaves the chart unchanged so you can compare a subset with the full snapshot.

## How to read the numbers

Count distinct users per team, then check effective grants together. A user can appear in several bars. Each bar uses all accounts as its denominator. The JSON separates the permissions to review from the duties that require a business decision.

Supply one effective grant per user and permission with the last use time. Status must be active, departed or suspended. The request and approve pair assumes a single payment system. Split exports by system. Review conflicting duties with the team owner before changing access. Never-used grants require separate handling.

## Analyze your own export

Match the header in [sample.csv](sample.csv). Every field is required. Use timestamps with UTC offsets or Z and set the cutoff to the time of your export.

```csv
user,team,status,permission,last_used
```

```sh
python3 access_review.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

| Exit | Meaning |
| --- | --- |
| 0 | Completed successfully |
| 1 | Review items found with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

Keep real exports and reports private. HTML contains the evidence even when a row is filtered out. The tool only reads supplied records. Verify findings with the responsible team before acting.

## Reproduce the visual

```sh
python3 -m unittest discover -v
python3 access_review.py --format svg > preview.svg
```

The [analysis code](access_review.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.
