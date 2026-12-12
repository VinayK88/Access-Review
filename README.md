# Access Review

Find unusual privileges within teams and separate stale grants from conflicting duties.

![Team × policy matrix and sensitivity across five settings](scenario.svg)

[Dashboard build and tests](https://github.com/VinayK88/Access-Review/actions/workflows/tests.yml) · [Analysis](studio.py) · [Scenario tests](test_studio.py) · [CSV format](sample.csv)

## Field example · Refund approval conflict

A ticketing agent changed teams but retained a supervisor role. Can the agent both initiate and approve a refund?

The direct check finds zero conflicts. **agent-17** inherits request through refund_agent and approve through shift_lead → finance_review. The proposed removal is shift_lead because removing refund_agent would lose protected read access.

**Operational decision**  
The IAM analyst asks the refunds manager whether the supervisor assignment is still required. Check for transaction-level restrictions before classifying a control failure. After an approved change, rerun a fresh export and verify read access remains and the conflict is gone.

**Try the fictional airline case**

```sh
python3 case_study.py --html > case-report.html
```

[Input CSV](case.csv) · [Policy and cutoff](case.json) · [Expected evidence](case-result.json) · [Decision test](test_case.py)

<details>
<summary>Using an operational export</summary>

Join a role assignment export with the application permission catalog and last-use records. Pseudonymize account IDs consistently. Keep direct assignments in the CSV and role inheritance in the policy. Use one resource scope per run.

Match the example headers and update the policy cutoff to the export time. Keep sensitive files outside this repository. Run locally with Python 3.11 or later.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > /path/to/result.json
```

The sample snapshot is December 1, 2026 at 12:00 UTC. This is a read-only exercise with fictional records. The script does not connect to enterprise systems or apply changes.

</details>

## Nested access and least-disruptive remediation

Direct grants reveal **30 identities** with conflicting duties. Expanding nested roles finds **71**, including **41** missed by the direct check.

**Synthetic benchmark** · [Methods](analysis_engine.py) · [Results](metrics.json) · [Verification](test_benchmark.py)

The synthetic policy gives admin both request and release, with release inheriting approve. Inspect the paths for each direct grant. The solver removes every route to one conflicting permission, explores both sides of each remaining conflict and memoizes equivalent states. It minimizes lost effective permissions first and removed direct grants second. Protected permissions must survive. A null option means manual review is required.

Role definitions are shared across the snapshot. The solver rejects cycles and can take exponential time with many intersecting conflicts. It only proposes direct grant changes.

<details>
<summary>Reproduce the comparison or test a different scenario</summary>

Run from the repository root with Python 3.11 or newer.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
python3 -m unittest discover -v
```

Edit the generated JSON to change assumptions or replace the example records. Open **evaluation.html** to filter the underlying evidence. The GitHub Actions demo archive includes both this report and the original interactive dashboard. Only synthetic inputs belong in public artifacts.

</details>

## Who still needs review if the dormancy window doubles?

Moving from 60 to 120 days reduces the review queue from **146 to 123** across 320 identities. Inspect the remaining users for conflicting duties, inactive accounts and unusual permissions.

These results come from a seeded synthetic dataset as of December 1, 2026 at noon UTC. The model runs locally with Python 3.11+ and the standard library.

## Explore the scenarios

```sh
git clone https://github.com/VinayK88/Access-Review.git
cd Access-Review
python3 studio.py > dashboard.html
```

Open **dashboard.html** in a browser. Select a setting under **Dormancy threshold**, filter the table by status, then select **Inspect** for the evidence. Export filtered JSON includes all matching pages. The chart and headline numbers always describe the full scenario.

You can also download **Access-Review-demo** from a successful GitHub Actions run while the artifact is available. Extract the archive before opening the dashboard.

### Method and assumptions

For every permission, subtract the subject from the team frequency and divide by the other team members. A rate below 15% triggers a rarity flag when at least five peers exist. This includes inactive peers and assumes each team is a useful comparison group. Rarity alone cannot establish misuse. Priority covers inactive accounts and payment conflicts. The heatmap counts overlapping flags.

Top eight teams by total rule hits. Peer rarity requires five other accounts. Validate business need before revoking access.

### Reproduce or replace the dataset

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
python3 -m unittest discover -v
```

For a local export, substitute its filename and actual cutoff. The dashboard embeds evidence for all five settings, even when filters hide rows. Keep real reports private. For large inputs, start with a bounded cohort because the browser loads all scenarios into memory.

---

## Single-snapshot CLI

The smaller [sample.csv](sample.csv) below is a separate worked example for checking individual decisions by hand.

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

### Run the snapshot report

```sh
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

### Reproduce the snapshot visual

```sh
python3 -m unittest discover -v
python3 access_review.py --format svg > preview.svg
```

The [analysis code](access_review.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.
