# Access Review

[![Python checks](https://github.com/VinayK88/Access-Review/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/VinayK88/Access-Review/actions/workflows/tests.yml) &nbsp; **Python 3.11+** · Offline CLI · Optional FastAPI service

Trace inherited permissions, spot conflicting duties and compare ways to remove access while preserving essential grants.

[Quick start](#quick-start) · [Dashboard](#interactive-dashboard) · [Benchmark](#synthetic-benchmark) · [Your data](#use-your-own-data) · [API + ML](#api-and-forecasting) · [Reference](#technical-reference)

![Agent 17 can request a refund through refund_agent and approve it through shift_lead and finance_review.](case-map.svg)

**Review the supervisor role first.** After a team change, `agent-17` can still request and approve a refund. Removing `shift_lead` would preserve the protected `read` grant. Confirm the business need and transaction controls with the refunds manager before changing access.

*Fictional airline case · December 1, 2026 at 12:00 UTC* &nbsp; [Input](case.csv) · [Policy](case.json) · [Evidence](case-result.json)

## Quick start

```sh
git clone https://github.com/VinayK88/Access-Review.git
cd Access-Review
python3 case_study.py --html > case-report.html
python3 studio.py > dashboard.html
```

Open `case-report.html` to inspect the case above or `dashboard.html` to explore a larger synthetic dataset.

**Prefer a ready-made demo?** Open a [successful workflow run](https://github.com/VinayK88/Access-Review/actions/workflows/tests.yml), download `Access-Review-demo` from **Artifacts** and unzip it. The archive also includes the benchmark report and JSON evidence.

## Interactive dashboard

Change the **Dormancy threshold** from 60 to 120 days. The queue falls from **146 to 123** of 320 identities. Inspect an active user with recent grants to see why a conflict can survive either threshold.

[![Team × policy matrix and sensitivity across five settings. Synthetic dashboard preview.](scenario.svg)](scenario.svg)

Choose a setting, filter the queue and select **Inspect** to see the evidence. **Export filtered JSON** includes matches from every page. The charts always show the full scenario.

<details>
<summary>How to read the chart and reproduce the dashboard</summary>

The heatmap counts each matching rule, so a user can contribute to multiple cells. A permission is rare when fewer than 15% of at least five other team members hold it. The comparison includes inactive peers. Check that the team is an appropriate peer group.

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
```

[Scenario model](studio.py) · [Dashboard template](template.html) · [Visual generator](figure.py) · [Scenario tests](test_studio.py)

</details>

## Synthetic benchmark

### How many conflicts do direct grants miss?

| Permission check | Identities with conflicting duties |
| --- | ---: |
| Direct grants only | 30 |
| Direct and inherited grants | 71 |

**41 additional identities** have conflicts that only appear after expanding roles. This comparison uses the synthetic role hierarchy. The dashboard above evaluates the grants present in the CSV.

[Results](metrics.json) · [Algorithm](analysis_engine.py) · [Tests](test_benchmark.py)

<details>
<summary>Method, assumptions and reproduction steps</summary>

The engine expands each role into its effective permissions and retains a shortest path from each grant. To resolve a conflict, it tests removing all routes to either permission. It minimizes effective permissions lost, then direct grants removed, while preserving protected access. A null recommendation requires manual review.

**Limits**  
Role definitions apply to the entire export. Cycles are rejected. Overlapping conflicts can make the search exponential. A permission combination alone cannot establish misuse.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
```

Edit `experiment.json` to change the data or assumptions, then rerun the last two commands. Open `evaluation.html` to filter the evidence.

</details>

## API and forecasting

[![Service verification](https://github.com/VinayK88/Access-Review/actions/workflows/service.yml/badge.svg?branch=main)](https://github.com/VinayK88/Access-Review/actions/workflows/service.yml) · [Run with Docker](OPERATIONS.md) · [Example request](example.json) · [Model card](MODEL.md)

**Does a reviewer flag the assignment within seven days?** The optional forecasting experiment ranks cases for review. The operational analysis still uses the explicit rules and assumptions described above.

| Synthetic time split | Result |
| --- | ---: |
| Training rows available before cutoff | 473 |
| Held-out records | 120 |
| Constant baseline Brier score | 0.2243 |
| Logistic model Brier score | 0.1288 |
| Positive outcomes among the top 24 | 20 |

Lower Brier scores indicate smaller squared probability errors. The simulation generates outcomes from the input features. These results test the evaluation pipeline and cannot establish performance on real records.

The local service accepts **Entra ID role assignments joined to HR and application data** in a prepared JSON format. It returns the case evidence and keeps aggregate history in PostgreSQL or SQLite. It requires no access to a live vendor account.

## Use your own data

For the nested case, supply direct assignments in the CSV and map role inheritance, conflicting pairs and protected grants in the policy. Use one application scope per run. For the dashboard and snapshot CLI, supply effective grants. Each user and permission pair must be unique. Use `active`, `departed` or `suspended` and a last-use timestamp. Never-used grants need separate treatment.

```csv
user,team,status,permission,last_used
```

Match [case.csv](case.csv) and adapt [case.json](case.json) to your export. Set `as_of` to the snapshot time. Include a UTC offset or `Z` on every timestamp.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > result.json
```

> [!IMPORTANT]
> Keep real exports and generated reports outside public repositories. HTML reports contain the underlying evidence even when rows are hidden. These tools work on local files and do not change live systems.

## Technical reference

<details>
<summary>Single-snapshot CLI, sample output and exit codes</summary>

The [small sample](sample.csv) is separate from the airline case and the larger dashboard.

![Snapshot report for Access Review](preview.svg)

The finance account **u1** recently used both grants. Checking dormancy alone would miss its conflicting duties. **u2** needs an offboarding check first, even though its export grant is also stale.

| Account | Request | Approve | Export | Read | Admin |
| --- | :---: | :---: | :---: | :---: | :---: |
| u1 | Recent | Recent | | | |
| u2 | | | Stale | | |
| u3 | | | | Recent | |
| u4 | | | | | Stale |

The matrix shows grant usage. Account status is checked separately, so a recently used grant on a departed account still triggers review.

The snapshot flags inactive accounts, request and approve conflicts, and grants unused for at least 90 days. An account can trigger several rules.

```sh
python3 access_review.py --format html > report.html
python3 access_review.py --format svg > preview.svg
python3 access_review.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

Replace the example cutoff with your snapshot time. The chart shows up to eight groups. JSON includes the full analysis.

| Exit code | Meaning |
| ---: | --- |
| 0 | Completed successfully |
| 1 | Findings present with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

[CLI source](access_review.py) · [Renderer](visuals.py) · [Report tests](test_reports.py)

</details>

<details>
<summary>Verify the case and run the test suite</summary>

```sh
python3 case_study.py | diff - case-result.json
python3 -m unittest discover -v
```

The [workflow](.github/workflows/tests.yml) runs unit tests on Python 3.11 and 3.13. A separate browser job uses Playwright to test the dashboard and package the demo. Playwright is only needed for browser testing.

[Case runner](case_study.py) · [Decision test](test_case.py) · [Benchmark runner](benchmark.py) · [Browser checks](browser_check.py)

</details>
