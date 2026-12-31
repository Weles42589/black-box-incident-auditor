# Probability Grid - INC-20-11

- **Actual posterior (detected patterns: BLIND_WORK, NO_RECOVERY_ALERT):** **41.1%**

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
| 11 | NO_RECOVERY_ALERT + RESOURCE_DEFICIT | 15.0 | x3.2400 | **36.4** | No |  |
| 12 | FALSE_RESOLUTION | 15.0 | x2.5000 | **30.6** | No |  |
| 13 | BLIND_WORK | 15.0 | x2.2000 | **28.0** | No |  |
| 14 | NO_RECOVERY_ALERT | 15.0 | x1.8000 | **24.1** | No |  |
| 15 | RESOURCE_DEFICIT | 15.0 | x1.8000 | **24.1** | No |  |
| 16 | (none) | 15.0 | x1.0000 | **15.0** | No |  |

## Sensitivity Analysis (LR +/-20%)

| Pattern Subset | Posterior Base (%) | LR -20% (%) | LR +20% (%) | D Lo (pp) | D Hi (pp) | Actual |
|---------------|-------------------|-------------|-------------|-----------|-----------|--------|
| BLIND_WORK + NO_RECOVERY_ALERT | 41.1 | 30.9 | 50.2 | -10.2 | 9.0 | **v** |
| BLIND_WORK | 28.0 | 23.7 | 31.8 | -4.3 | 3.8 |  |
| NO_RECOVERY_ALERT | 24.1 | 20.3 | 27.6 | -3.8 | 3.5 |  |
| (none) | 15.0 | 15.0 | 15.0 | 0.0 | 0.0 |  |
