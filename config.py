# config.py

RISK_CONFIG = {
    "base_prior_probability": 0.15,
    "max_risk_cap": 0.92,
    "likelihood_ratios": {
        "FALSE_RESOLUTION": 2.5,
        "BLIND_WORK": 2.2,
        "TOXIC_IGNORE": 2.0,
        "NO_RECOVERY_ALERT": 1.8,
        "RESOURCE_DEFICIT": 1.8
    }
}

DETECTION_THRESHOLDS = {
    "false_resolution_max_duration_sec": 300,
    "relapse_window_min": 240,
    "min_active_agents": 2
}