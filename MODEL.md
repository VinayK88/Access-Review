# Reviewer flag prediction

**Does a reviewer flag the assignment within seven days?** Use this experiment to evaluate a review queue. The service leaves all enforcement and operational decisions to the reviewer.

## Feature contract

| Input at decision time | Definition |
| --- | --- |
| `inactive_days` | Days since the grant was used |
| `other_grants` | Other active grants on this identity |
| `team_prevalence_pct` | Percent of other team members with this permission |
| `recent_role_changes` | Role changes in the last 30 days |

Each JSON record contains a unique event `id`, an observation date `observed`, the date the outcome became available `known`, the feature object `x` and a binary outcome `y` (1 for yes, 0 for no). Use ISO calendar dates. Only include values available when the forecast would have been made.

## Evaluation design

1. Sort by observation date. Reserve the last fifth for a future-period test, keeping dates together.
2. Exclude training labels unavailable before the cutoff. In the synthetic run 7 rows are excluded. No test outcomes affect scaling or fitting.
3. Standardize with training statistics. Fit L2-regularized logistic regression with 100 full-batch gradient steps, learning rate 0.35 and penalty 0.015 on slopes.
4. Compare probability error with the constant training prevalence. Rank the test set by probability and assess the top fifth. The candidate uses this same frozen training fit.

### Synthetic holdout · 2025-04-25 onward

| Training | Test | Event rate | Baseline Brier | Model Brier | Precision at 24 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 473 | 120 | 33.3% | 0.2243 | 0.1288 | 83.3% |

### Calibration by nonempty probability band

| Examples | Mean predicted | Observed |
| ---: | ---: | ---: |
| 63 | 8.9% | 7.9% |
| 20 | 28.4% | 35.0% |
| 16 | 47.2% | 62.5% |
| 12 | 70.8% | 75.0% |
| 9 | 86.9% | 100.0% |

Compare predicted and observed rates before interpreting a score as a probability. The simulator deliberately increases the event rate during the final period. The labels come from a stochastic logistic process with the same features the model sees. A good score is expected here. Real deployment needs independent labels, cohort checks, operational cost estimates and a new prospective evaluation.

Reviewers can disagree. Compare results for small teams before relying on peer frequency. A review flag does not establish abuse.

## Reproduce

```sh
python3 forecast.py --example > history.json
python3 forecast.py history.json --score '{"inactive_days":75,"other_grants":9,"team_prevalence_pct":50,"recent_role_changes":3}'
python3 -m unittest test_forecast
```

The prediction includes signed log-odds contributions. Add the intercept and terms, then apply the sigmoid to recover the estimate. Contributions describe the model, not causation. Each run fits from scratch. The CLI accepts 100–10,000 events and requires at least 50 mature training labels spanning both outcomes.

[Estimator](forecast.py) · [Full results](evaluation.json) · [Reproduction tests](test_forecast.py)
