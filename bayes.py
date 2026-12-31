# bayes.py
"""Bayesian probability utilities for the Black Box Incident Auditor."""

import yaml
import os
from typing import Optional


def prior_to_odds(prior: float) -> float:
    """Convert prior probability to odds: O = P / (1 - P)."""
    if prior <= 0 or prior >= 1:
        raise ValueError(f"prior must be in (0, 1), got {prior}")
    return prior / (1.0 - prior)


def apply_lr(odds: float, lr: float) -> float:
    """Multiply odds by a likelihood ratio."""
    return odds * lr


def odds_to_prob(odds: float) -> float:
    """Convert odds back to probability: P = O / (1 + O)."""
    return odds / (1.0 + odds)


def cap_probability(p: float, max_cap: float = 0.92) -> tuple[float, bool]:
    """Cap probability at max_cap. Returns (capped_value, was_capped)."""
    if p > max_cap:
        return max_cap, True
    return p, False


# ---------------------------------------------------------------------------
# Load priors from YAML
# ---------------------------------------------------------------------------
PRIORS_PATH = "priors.yaml"

_default_prior = 0.15
_max_risk_cap = 0.92
_by_system: dict[str, float] = {}


def _load_priors():
    global _default_prior, _max_risk_cap, _by_system
    path = PRIORS_PATH
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        d = data.get("default", {}) or {}
        _default_prior = float(d.get("prior", 0.15))
        _max_risk_cap = float(data.get("max_risk_cap", 0.92))
        for sys_name, cfg in (data.get("by_system", {}) or {}).items():
            _by_system[sys_name] = float(cfg.get("prior", _default_prior))
    else:
        # Fallback: use config.py values
        try:
            from config import RISK_CONFIG  # type: ignore
            _default_prior = RISK_CONFIG["base_prior_probability"]
            _max_risk_cap = RISK_CONFIG["max_risk_cap"]
        except ImportError:
            pass


_load_priors()


def get_prior(system_name: Optional[str] = None) -> float:
    """Return prior probability for a given system, or default."""
    if system_name and system_name in _by_system:
        return _by_system[system_name]
    return _default_prior


def get_max_cap() -> float:
    return _max_risk_cap


def compute_posterior(detected_patterns: list[str],
                      pattern_lrs: dict[str, float],
                      prior: Optional[float] = None,
                      system: Optional[str] = None) -> dict:
    """Compute Bayesian posterior from detected patterns & LR values.

    Returns dict with: prior_percent, posterior_percent,
    applied_likelihood_ratios, capped.
    """
    p = prior if prior is not None else get_prior(system)
    odds = prior_to_odds(p)
    applied: dict[str, float] = {}

    for pat in sorted(set(detected_patterns)):
        lr = pattern_lrs.get(pat, 1.0)
        if lr > 1.0:
            odds = apply_lr(odds, lr)
            applied[pat] = lr

    posterior = odds_to_prob(odds)
    posterior, capped = cap_probability(posterior, get_max_cap())

    return {
        "prior_percent": round(p * 100, 1),
        "posterior_percent": round(posterior * 100, 1),
        "applied_likelihood_ratios": applied,
        "capped": capped,
        "prior_raw": round(p, 4),
        "posterior_raw": round(posterior, 4),
    }
