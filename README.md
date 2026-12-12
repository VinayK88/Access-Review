# Access Review

Identify conflicting financial permissions and grants left on inactive accounts.

## Try it

Run inside this folder with Python 3.11 or newer. The default run uses [synthetic records](sample.csv) and a fixed cutoff of noon UTC on December 1, 2026.

```sh
python3 access_review.py
python3 -m unittest discover
python3 access_review.py sample.csv --as-of 2026-12-01T12:00:00Z
```

## Interpret the report

Supply one effective grant per user and permission with the last use time. Status must be active, departed or suspended. The request and approve pair assumes a single payment system. Split exports by system. Review conflicting duties with the team owner before changing access. Never-used grants require separate handling.

Use the exact CSV header shown below. All fields are required. Include an offset or Z on timestamps. Use a consistent snapshot at the cutoff.

```csv
user,team,status,permission,last_used
```

Reports go to standard output. Add `--fail-on-findings` to return exit code 1 when the queue has entries. Invalid input returns 2. Keep real exports and reports outside the repository.

## Sample result

```json
{
  "accounts": 4,
  "findings": [
    {
      "user": "u1",
      "team": "finance",
      "status": "active",
      "days_since_use": {
        "request": 1,
        "approve": 2
      },
      "reasons": [
        "can request and approve"
      ]
    },
    {
      "user": "u2",
      "team": "sales",
      "status": "departed",
      "days_since_use": {
        "export": 275
      },
      "reasons": [
        "inactive account retains access",
        "unused grant for at least 90 days"
      ]
    },
    {
      "user": "u4",
      "team": "ops",
      "status": "active",
      "days_since_use": {
        "admin": 90
      },
      "reasons": [
        "unused grant for at least 90 days"
      ]
    }
  ]
}
```
