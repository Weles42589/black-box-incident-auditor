# probability_grid.py
import itertools, os, json
from typing import Optional
from bayes import prior_to_odds, apply_lr, odds_to_prob, cap_probability, get_prior, get_max_cap
from analyzer import analyze_incident

def _load_pattern_lrs():
    import yaml
    path = "patterns.yaml"
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        lrs = {}
        for p in data.get("patterns", []):
            lrs[p["name"]] = float(p.get("lr", 1.0))
        return lrs
    try:
        from config import RISK_CONFIG
        return RISK_CONFIG.get("likelihood_ratios", {})
    except ImportError:
        return {}

PATTERN_LRS = _load_pattern_lrs()


def build_grid(incident_id, detected_patterns, prior=None, system=None):
    all_patterns = sorted(PATTERN_LRS.keys())
    p = prior if prior is not None else get_prior(system)
    base_odds = prior_to_odds(p)
    max_cap = get_max_cap()
    rows = []
    for r in range(len(all_patterns) + 1):
        for combo in itertools.combinations(all_patterns, r):
            subset = list(combo)
            lr_product = 1.0
            for pat in subset:
                lr_product *= PATTERN_LRS.get(pat, 1.0)
            odds = base_odds * lr_product
            posterior = odds_to_prob(odds)
            post_capped, was_capped = cap_probability(posterior, max_cap)
            rows.append({
                "subset": subset,
                "prior": round(p * 100, 1),
                "lr_product": round(lr_product, 4),
                "posterior_raw": round(posterior * 100, 1),
                "posterior": round(post_capped * 100, 1),
                "capped": was_capped,
            })
    rows.sort(key=lambda r: r["posterior"], reverse=True)
    for i, row in enumerate(rows):
        row["rank"] = i + 1
    actual_set = set(detected_patterns)
    for row in rows:
        row["is_actual"] = set(row["subset"]) == actual_set
    return rows


def build_sensitivity_grid(incident_id, detected_patterns, prior=None, system=None):
    p = prior if prior is not None else get_prior(system)
    base_odds = prior_to_odds(p)
    max_cap = get_max_cap()
    relevant = [pt for pt in sorted(PATTERN_LRS.keys()) if pt in detected_patterns]
    rows = []
    for r in range(len(relevant) + 1):
        for combo in itertools.combinations(relevant, r):
            subset = list(combo)
            lr_prod = lr_prod_lo = lr_prod_hi = 1.0
            for pt in subset:
                lr = PATTERN_LRS.get(pt, 1.0)
                lr_prod *= lr
                lr_prod_lo *= lr * 0.8
                lr_prod_hi *= lr * 1.2
            base_post = odds_to_prob(base_odds * lr_prod)
            lo_post = odds_to_prob(base_odds * lr_prod_lo)
            hi_post = odds_to_prob(base_odds * lr_prod_hi)
            base_c, _ = cap_probability(base_post, max_cap)
            lo_c, _ = cap_probability(lo_post, max_cap)
            hi_c, _ = cap_probability(hi_post, max_cap)
            rows.append({
                "subset": subset,
                "posterior_base": round(base_c * 100, 1),
                "posterior_lr_m20": round(lo_c * 100, 1),
                "posterior_lr_p20": round(hi_c * 100, 1),
                "delta_lo": round((lo_c - base_c) * 100, 1),
                "delta_hi": round((hi_c - base_c) * 100, 1),
            })
    rows.sort(key=lambda r: r["posterior_base"], reverse=True)
    actual_set = set(detected_patterns)
    for row in rows:
        row["is_actual"] = set(row["subset"]) == actual_set
    return rows


def format_grid_markdown(grid, incident_id):
    lines = [
        "## Full Subset Enumeration",
        "",
        "| Rank | Pattern Subset | Prior (%) | LR Product | Posterior (%) | Capped | Actual |",
        "|------|---------------|-----------|------------|---------------|--------|--------|",
    ]
    for row in grid:
        ss = " + ".join(row["subset"]) if row["subset"] else "(none)"
        a = "**v**" if row.get("is_actual") else ""
        lines.append(
            f"| {row['rank']} | {ss} | {row['prior']} | "
            f"x{row['lr_product']:.4f} | **{row['posterior']}** | "
            f"{'Yes' if row['capped'] else 'No'} | {a} |"
        )
    lines.append("")
    return "\n".join(lines)


def format_sensitivity_markdown(sens, incident_id):
    lines = [
        "## Sensitivity Analysis (LR +/-20%)",
        "",
        "| Pattern Subset | Posterior Base (%) | LR -20% (%) | LR +20% (%) | D Lo (pp) | D Hi (pp) | Actual |",
        "|---------------|-------------------|-------------|-------------|-----------|-----------|--------|",
    ]
    for row in sens:
        ss = " + ".join(row["subset"]) if row["subset"] else "(none)"
        a = "**v**" if row.get("is_actual") else ""
        lines.append(
            f"| {ss} | {row['posterior_base']} | "
            f"{row['posterior_lr_m20']} | {row['posterior_lr_p20']} | "
            f"{row['delta_lo']} | {row['delta_hi']} | {a} |"
        )
    lines.append("")
    return "\n".join(lines)


def generate_probability_grid_report(json_path):
    result = analyze_incident(json_path)
    incident_id = result.get("incident_id", "UNKNOWN")
    detected = result.get("detected_patterns", [])
    # Use default prior (15%) for consistency with audit reports
    grid = build_grid(incident_id, detected, prior=0.15)
    sens = build_sensitivity_grid(incident_id, detected, prior=0.15)
    risk = result.get("risk_assessment", {})
    header = (
        f"# Probability Grid - {incident_id}\n\n"
        f"- **Actual posterior (detected patterns: "
        f"{', '.join(detected) or 'none'}):** "
        f"**{risk.get('posterior_percent', 'N/A')}%**\n\n"
    )
    return (
        header + format_grid_markdown(grid, incident_id)
        + "\n" + format_sensitivity_markdown(sens, incident_id)
    )


if __name__ == "__main__":
    import sys
    os.makedirs("reports", exist_ok=True)
    targets = sys.argv[1:] if len(sys.argv) > 1 else [
        "data/INC-31-07.json", "data/INC-20-11.json",
    ]
    for path in targets:
        if not os.path.exists(path):
            print(f"Missing: {path}")
            continue
        md = generate_probability_grid_report(path)
        base = os.path.splitext(os.path.basename(path))[0]
        out_path = f"reports/PROB_GRID_{base}.md"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Saved: {out_path}")


