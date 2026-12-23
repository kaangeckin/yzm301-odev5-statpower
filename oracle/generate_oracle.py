"""Generate verified oracle CSV datasets (35 core vectors + 540+ grid vectors).

Uses independent SciPy reference math (independent from engine.py) to cross-check
continuous vs integer-rounded sample sizes and produce reproducible CSV tables.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from scipy import optimize, stats


def ref_power(n1: float, n2: float, d: float, alpha: float, tails: int) -> tuple[float, float, float, float]:
    df = n1 + n2 - 2.0
    ncp = abs(d) * math.sqrt((n1 * n2) / (n1 + n2))
    if tails == 1:
        crit = float(stats.t.ppf(1.0 - alpha, df))
        upper = float(stats.nct.sf(crit, df, ncp))
        if not math.isfinite(upper):
            upper = 1.0 if ncp > crit else 0.0
        pwr = upper
    else:
        crit = float(stats.t.ppf(1.0 - alpha / 2.0, df))
        upper = float(stats.nct.sf(crit, df, ncp))
        if not math.isfinite(upper):
            upper = 1.0 if ncp > crit else 0.0
        lower = float(stats.nct.cdf(-crit, df, ncp))
        if not math.isfinite(lower):
            lower = 0.0
        pwr = min(1.0, upper + lower)
    return pwr, crit, df, ncp


def ref_a_priori(d: float, alpha: float, target_power: float, ratio: float, tails: int) -> dict:
    min_n1 = 2
    min_n2 = max(2, int(round(min_n1 * ratio)))
    p0, c0, df0, ncp0 = ref_power(min_n1, min_n2, d, alpha, tails)
    if p0 >= target_power:
        return {
            "n1_cont": float(min_n1),
            "n1": min_n1,
            "n2": min_n2,
            "n_total": min_n1 + min_n2,
            "actual_power": round(p0, 4),
            "critical": round(c0, 4),
            "df": int(df0),
            "ncp": round(ncp0, 4),
        }

    lo, hi = 2.0, 16.0
    while ref_power(hi, max(2.0, hi * ratio), d, alpha, tails)[0] < target_power:
        lo = hi
        hi *= 2.0

    n1_cont = float(
        optimize.brentq(
            lambda x: ref_power(x, max(2.0, x * ratio), d, alpha, tails)[0] - target_power,
            lo,
            hi,
            xtol=1e-10,
            rtol=1e-10,
        )
    )
    if math.isclose(ratio, 1.0):
        n1 = max(2, math.ceil(n1_cont))
        while n1 > 2 and ref_power(n1 - 1, n1 - 1, d, alpha, tails)[0] >= target_power:
            n1 -= 1
        while ref_power(n1, n1, d, alpha, tails)[0] < target_power:
            n1 += 1
        n2 = n1
    else:
        n1 = max(2, math.floor(n1_cont))
        n2 = max(2, int(round(n1 * ratio)))
        while ref_power(n1, n2, d, alpha, tails)[0] < target_power:
            n1 += 1
            n2 = max(2, int(round(n1 * ratio)))
        while n1 > 2:
            pn1 = n1 - 1
            pn2 = max(2, int(round(pn1 * ratio)))
            if ref_power(pn1, pn2, d, alpha, tails)[0] >= target_power:
                n1, n2 = pn1, pn2
            else:
                break

    p, c, df, ncp = ref_power(n1, n2, d, alpha, tails)
    return {
        "n1_cont": round(n1_cont, 4),
        "n1": n1,
        "n2": n2,
        "n_total": n1 + n2,
        "actual_power": round(p, 4),
        "critical": round(c, 4),
        "df": int(df),
        "ncp": round(ncp, 4),
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent

    # 1. Core 35 oracle vectors (including manual examples & boundary cases)
    core_cases = [
        # (id, category, mode, tails, d, alpha, power, ratio, n1_in, n2_in)
        ("V01", "contract_example", "a-priori", 2, 0.5, 0.05, 0.95, 1.0, "", ""),
        ("V02", "standard", "a-priori", 2, 0.5, 0.05, 0.80, 1.0, "", ""),
        ("V03", "standard", "a-priori", 2, 0.2, 0.05, 0.80, 1.0, "", ""),
        ("V04", "standard", "a-priori", 2, 0.8, 0.05, 0.80, 1.0, "", ""),
        ("V05", "standard", "a-priori", 2, 0.5, 0.01, 0.80, 1.0, "", ""),
        ("V06", "standard", "a-priori", 2, 0.5, 0.01, 0.95, 1.0, "", ""),
        ("V07", "standard", "a-priori", 2, 0.3, 0.05, 0.90, 1.0, "", ""),
        ("V08", "standard", "a-priori", 2, 1.0, 0.05, 0.80, 1.0, "", ""),
        ("V09", "standard", "a-priori", 2, 1.2, 0.05, 0.90, 1.0, "", ""),
        ("V10", "one_tailed", "a-priori", 1, 0.5, 0.05, 0.80, 1.0, "", ""),
        ("V11", "one_tailed", "a-priori", 1, 0.5, 0.05, 0.95, 1.0, "", ""),
        ("V12", "one_tailed", "a-priori", 1, 0.2, 0.05, 0.80, 1.0, "", ""),
        ("V13", "one_tailed", "a-priori", 1, 0.8, 0.01, 0.90, 1.0, "", ""),
        ("V14", "one_tailed", "a-priori", 1, 0.35, 0.025, 0.85, 1.0, "", ""),
        ("V15", "unequal_ratio", "a-priori", 2, 0.5, 0.05, 0.80, 2.0, "", ""),
        ("V16", "unequal_ratio", "a-priori", 2, 0.5, 0.05, 0.95, 2.0, "", ""),
        ("V17", "unequal_ratio", "a-priori", 2, 0.5, 0.05, 0.80, 0.5, "", ""),
        ("V18", "unequal_ratio", "a-priori", 2, 0.5, 0.05, 0.80, 1.5, "", ""),
        ("V19", "unequal_ratio", "a-priori", 2, 0.4, 0.05, 0.90, 3.0, "", ""),
        ("V20", "unequal_ratio", "a-priori", 1, 0.6, 0.05, 0.85, 2.0, "", ""),
        ("V21", "boundary_small_d", "a-priori", 2, 0.05, 0.05, 0.80, 1.0, "", ""),
        ("V22", "boundary_small_d", "a-priori", 1, 0.08, 0.05, 0.80, 1.0, "", ""),
        ("V23", "boundary_large_d", "a-priori", 2, 3.0, 0.05, 0.80, 1.0, "", ""),
        ("V24", "boundary_large_d", "a-priori", 2, 5.0, 0.05, 0.80, 1.0, "", ""),
        ("V25", "boundary_large_d", "a-priori", 1, 4.0, 0.01, 0.95, 1.0, "", ""),
        ("V26", "boundary_power_le_alpha", "a-priori", 2, 0.5, 0.05, 0.05, 1.0, "", ""),
        ("V27", "boundary_power_le_alpha", "a-priori", 2, 0.5, 0.10, 0.05, 1.0, "", ""),
        ("V28", "boundary_power_le_alpha", "a-priori", 1, 0.2, 0.05, 0.04, 1.0, "", ""),
        ("V29", "post_hoc_contract", "post-hoc", 2, 0.5, 0.05, "", "", 105, 105),
        ("V30", "post_hoc_standard", "post-hoc", 2, 0.5, 0.05, "", "", 64, 64),
        ("V31", "post_hoc_one_tailed", "post-hoc", 1, 0.5, 0.05, "", "", 51, 51),
        ("V32", "post_hoc_unequal", "post-hoc", 2, 0.5, 0.05, "", "", 48, 96),
        ("V33", "post_hoc_small_d_lower_tail", "post-hoc", 2, 0.05, 0.05, "", "", 10, 10),
        ("V34", "post_hoc_min_n", "post-hoc", 2, 0.8, 0.05, "", "", 2, 2),
        ("V35", "post_hoc_high_power", "post-hoc", 2, 0.8, 0.01, "", "", 100, 100),
    ]

    fieldnames = [
        "id", "category", "test", "mode", "tails", "d", "alpha", "power_in", "ratio",
        "n1_in", "n2_in", "n1_cont", "n1", "n2", "n_total", "actual_power", "critical", "df", "ncp",
    ]
    with (out_dir / "vectors_30.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for vid, cat, mode, tails, d, alpha, pwr_in, ratio, n1_in, n2_in in core_cases:
            if mode == "a-priori":
                res = ref_a_priori(d, alpha, pwr_in, ratio, tails)
            else:
                p, c, df, ncp = ref_power(n1_in, n2_in, d, alpha, tails)
                res = {
                    "n1_cont": "",
                    "n1": n1_in,
                    "n2": n2_in,
                    "n_total": n1_in + n2_in,
                    "actual_power": round(p, 4),
                    "critical": round(c, 4),
                    "df": int(df),
                    "ncp": round(ncp, 4),
                }
            writer.writerow({
                "id": vid, "category": cat, "test": "t2-indep", "mode": mode,
                "tails": tails, "d": d, "alpha": alpha, "power_in": pwr_in,
                "ratio": ratio, "n1_in": n1_in, "n2_in": n2_in, **res,
            })

    # 2. Large-scale 540-vector differential grid
    rows = []
    idx = 1
    for tails in (1, 2):
        for d in (0.15, 0.25, 0.4, 0.5, 0.7, 1.0, 1.5, 2.5):
            for alpha in (0.01, 0.05, 0.10):
                for pwr_in in (0.70, 0.80, 0.90, 0.95):
                    for ratio in (0.5, 1.0, 2.0):
                        res = ref_a_priori(d, alpha, pwr_in, ratio, tails)
                        rows.append({
                            "id": f"G{idx:04d}",
                            "category": "grid_a_priori",
                            "test": "t2-indep",
                            "mode": "a-priori",
                            "tails": tails,
                            "d": d,
                            "alpha": alpha,
                            "power_in": pwr_in,
                            "ratio": ratio,
                            "n1_in": "",
                            "n2_in": "",
                            **res,
                        })
                        idx += 1

    with (out_dir / "vectors_500.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(core_cases)} core vectors and {len(rows)} grid vectors.")


if __name__ == "__main__":
    main()
