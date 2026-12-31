# Organisational Audit — Enterprise Healthcare Network

- **Incidents analysed:** 2
- **Total events across all incidents:** 187
- **Mean TIME_GAP (signal → declaration):** 664.1 min (11.1 hrs)

## 1. Pattern Recurrence Rate

| Pattern | Count | Rate (%) |
|---------|-------|----------|
| BLIND_WORK | 1/2 | 50.0% |
| NO_RECOVERY_ALERT | 2/2 | 100.0% |
| RESOURCE_DEFICIT | 1/2 | 50.0% |

## 2. Violated SOP Share

| SOP Chapter | Violation Count | Share (%) |
|-------------|----------------|-----------|
| Alert Handling SOP | 0/2 | 0.0% |
| Change Management SOP | 1/2 | 50.0% |
| Incident Escalation SOP | 2/2 | 100.0% |
| Monitoring & Alerting SOP | 2/2 | 100.0% |
| Shift & Capacity Planning SOP | 1/2 | 50.0% |

## 3. Posterior Trend

| Incident | Posterior (%) | Detected Patterns |
|----------|--------------|-------------------|
| INC-20-11 | **41.1%** | BLIND_WORK, NO_RECOVERY_ALERT |
| INC-31-07 | **36.4%** | NO_RECOVERY_ALERT, RESOURCE_DEFICIT |

## 4. Summary Probability Grid

(Using all patterns from patterns.yaml — organisation-wide baseline).

## Full Subset Enumeration

| Rank | Pattern Subset | Prior (%) | LR Product | Posterior (%) | Capped | Actual |
|------|---------------|-----------|------------|---------------|--------|--------|
| 1 | BLIND_WORK + FALSE_RESOLUTION + NO_RECOVERY_ALERT + RESOURCE_DEFICIT | 15.0 | x17.8200 | **75.9** | No |  |
| 2 | BLIND_WORK + FALSE_RESOLUTION + NO_RECOVERY_ALERT | 15.0 | x9.9000 | **63.6** | No |  |
| 3 | BLIND_WORK + FALSE_RESOLUTION + RESOURCE_DEFICIT | 15.0 | x9.9000 | **63.6** | No |  |
| 4 | FALSE_RESOLUTION + NO_RECOVERY_ALERT + RESOURCE_DEFICIT | 15.0 | x8.1000 | **58.8** | No |  |
| 5 | BLIND_WORK + NO_RECOVERY_ALERT + RESOURCE_DEFICIT | 15.0 | x7.1280 | **55.7** | No |  |
| 6 | BLIND_WORK + FALSE_RESOLUTION | 15.0 | x5.5000 | **49.3** | No |  |
| 7 | FALSE_RESOLUTION + NO_RECOVERY_ALERT | 15.0 | x4.5000 | **44.3** | No |  |
| 8 | FALSE_RESOLUTION + RESOURCE_DEFICIT | 15.0 | x4.5000 | **44.3** | No |  |
| 9 | BLIND_WORK + NO_RECOVERY_ALERT | 15.0 | x3.9600 | **41.1** | No | **v** |
| 10 | BLIND_WORK + RESOURCE_DEFICIT | 15.0 | x3.9600 | **41.1** | No |  |
| 11 | NO_RECOVERY_ALERT + RESOURCE_DEFICIT | 15.0 | x3.2400 | **36.4** | No | **v** |
| 12 | FALSE_RESOLUTION | 15.0 | x2.5000 | **30.6** | No |  |
| 13 | BLIND_WORK | 15.0 | x2.2000 | **28.0** | No |  |
| 14 | NO_RECOVERY_ALERT | 15.0 | x1.8000 | **24.1** | No |  |
| 15 | RESOURCE_DEFICIT | 15.0 | x1.8000 | **24.1** | No |  |
| 16 | (none) | 15.0 | x1.0000 | **15.0** | No |  |
