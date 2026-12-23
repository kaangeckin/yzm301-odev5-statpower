"""Core statistical power calculation engine (clean-room implementation).

Single source of truth for all calculations. CLI, MCP server, and AI agent
are thin layers that delegate exclusively to this module.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict

from scipy import optimize, stats


class PowerAnalysisError(ValueError):
    """Raised when input parameters violate statistical or domain constraints."""


@dataclass(frozen=True)
class PowerResult:
    """Structured result matching the CLI and MCP output contract."""

    n1: int
    n2: int
    n_total: int
    actual_power: float
    critical: float
    df: int
    ncp: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "n1": int(self.n1),
            "n2": int(self.n2),
            "n_total": int(self.n_total),
            "actual_power": round(float(self.actual_power), 4),
            "critical": round(float(self.critical), 4),
            "df": int(self.df),
            "ncp": round(float(self.ncp), 4),
        }


def _validate_common(d: float, alpha: float, tails: int) -> None:
    if tails not in (1, 2):
        raise PowerAnalysisError(f"tails must be 1 or 2, got {tails}")
    if not isinstance(d, (int, float)) or not math.isfinite(d) or d <= 0:
        raise PowerAnalysisError(f"effect size d must be a finite number > 0, got {d}")
    if not isinstance(alpha, (int, float)) or not math.isfinite(alpha) or not (0.0 < alpha < 1.0):
        raise PowerAnalysisError(f"alpha must be in (0, 1), got {alpha}")


def _raw_t2_indep_metrics(
    n1: float, n2: float, d: float, alpha: float, tails: int
) -> tuple[float, float, float, float]:
    """Compute (power, critical_t, df, ncp) for possibly continuous n1, n2."""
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
        # Include both upper and lower tails (exact two-tailed noncentral t power);
        # guard against SciPy nct.cdf underflow returning NaN at extreme ncp.
        lower = float(stats.nct.cdf(-crit, df, ncp))
        if not math.isfinite(lower):
            lower = 0.0
        pwr = min(1.0, upper + lower)
    return pwr, crit, df, ncp


def compute_t2_indep_post_hoc(
    *,
    d: float,
    alpha: float,
    n1: int,
    n2: int,
    tails: int = 2,
) -> PowerResult:
    """Compute achieved power (post hoc) for two independent means t-test."""
    _validate_common(d=d, alpha=alpha, tails=tails)
    if not isinstance(n1, int) or isinstance(n1, bool) or n1 < 2:
        raise PowerAnalysisError(f"n1 must be an integer >= 2, got {n1}")
    if not isinstance(n2, int) or isinstance(n2, bool) or n2 < 2:
        raise PowerAnalysisError(f"n2 must be an integer >= 2, got {n2}")

    pwr, crit, df, ncp = _raw_t2_indep_metrics(float(n1), float(n2), float(d), float(alpha), tails)
    return PowerResult(
        n1=n1,
        n2=n2,
        n_total=n1 + n2,
        actual_power=pwr,
        critical=crit,
        df=int(df),
        ncp=ncp,
    )


def compute_t2_indep_a_priori(
    *,
    d: float,
    alpha: float,
    power: float,
    ratio: float = 1.0,
    tails: int = 2,
) -> PowerResult:
    """Compute required sample sizes (a priori) for two independent means t-test.

    Matches G*Power 3.1.9.7 t2-indep integer rounding and allocation ratio rules:
    - Minimum group size is n1 >= 2, n2 >= 2.
    - Continuous root n1* is solved via exponential bracketing + Brent's method.
    - Integer (n1, n2) preserves ratio N2/N1 while guaranteeing actual_power >= target.
    """
    _validate_common(d=d, alpha=alpha, tails=tails)
    if not isinstance(power, (int, float)) or not math.isfinite(power) or not (0.0 < power < 1.0):
        raise PowerAnalysisError(f"power must be in (0, 1), got {power}")
    if not isinstance(ratio, (int, float)) or not math.isfinite(ratio) or ratio <= 0.0:
        raise PowerAnalysisError(f"ratio must be a finite number > 0, got {ratio}")

    d = float(d)
    alpha = float(alpha)
    target_power = float(power)
    ratio = float(ratio)

    # Minimum valid group sizes (n1 >= 2, n2 >= 2)
    min_n1 = 2
    min_n2 = max(2, int(round(min_n1 * ratio)))
    min_pwr, min_crit, min_df, min_ncp = _raw_t2_indep_metrics(
        float(min_n1), float(min_n2), d, alpha, tails
    )
    if min_pwr >= target_power:
        return PowerResult(
            n1=min_n1,
            n2=min_n2,
            n_total=min_n1 + min_n2,
            actual_power=min_pwr,
            critical=min_crit,
            df=int(min_df),
            ncp=min_ncp,
        )

    # Normal approximation for initial bracket seed
    z_alpha = float(stats.norm.ppf(1.0 - alpha / tails))
    z_beta = float(stats.norm.ppf(target_power))
    n1_seed = max(2.0, ((1.0 + 1.0 / ratio) * (z_alpha + z_beta) ** 2) / (d * d))

    def objective(n1_val: float) -> float:
        n2_val = max(2.0, n1_val * ratio)
        p, _, _, _ = _raw_t2_indep_metrics(n1_val, n2_val, d, alpha, tails)
        return p - target_power

    lo = 2.0
    hi = max(4.0, n1_seed * 1.5)
    max_n = 1e8
    while objective(hi) < 0.0:
        lo = hi
        hi *= 2.0
        if hi > max_n:
            raise PowerAnalysisError(
                f"required sample size exceeds maximum supported limit ({int(max_n)})"
            )

    n1_star = float(optimize.brentq(objective, lo, hi, xtol=1e-10, rtol=1e-10, maxiter=200))

    if math.isclose(ratio, 1.0, rel_tol=1e-12, abs_tol=1e-12):
        n1 = max(2, math.ceil(n1_star))
        while n1 > 2 and _raw_t2_indep_metrics(float(n1 - 1), float(n1 - 1), d, alpha, tails)[0] >= target_power:
            n1 -= 1
        while _raw_t2_indep_metrics(float(n1), float(n1), d, alpha, tails)[0] < target_power:
            n1 += 1
        n2 = n1
    else:
        n1 = max(2, math.floor(n1_star))
        n2 = max(2, int(round(n1 * ratio)))
        while _raw_t2_indep_metrics(float(n1), float(n2), d, alpha, tails)[0] < target_power:
            n1 += 1
            n2 = max(2, int(round(n1 * ratio)))
        while n1 > 2:
            prev_n1 = n1 - 1
            prev_n2 = max(2, int(round(prev_n1 * ratio)))
            if _raw_t2_indep_metrics(float(prev_n1), float(prev_n2), d, alpha, tails)[0] >= target_power:
                n1, n2 = prev_n1, prev_n2
            else:
                break

    pwr, crit, df, ncp = _raw_t2_indep_metrics(float(n1), float(n2), d, alpha, tails)
    return PowerResult(
        n1=n1,
        n2=n2,
        n_total=n1 + n2,
        actual_power=pwr,
        critical=crit,
        df=int(df),
        ncp=ncp,
    )


def calculate(
    *,
    test: str,
    mode: str,
    tails: int = 2,
    d: float | None = None,
    alpha: float | None = None,
    power: float | None = None,
    ratio: float = 1.0,
    n1: int | None = None,
    n2: int | None = None,
) -> PowerResult:
    """Unified entry point used by CLI, MCP server, and tests."""
    if test != "t2-indep":
        raise PowerAnalysisError(
            f"unsupported test family '{test}'; this implementation supports 't2-indep'"
        )
    if d is None:
        raise PowerAnalysisError("missing required parameter: d")
    if alpha is None:
        raise PowerAnalysisError("missing required parameter: alpha")

    if mode == "a-priori":
        if power is None:
            raise PowerAnalysisError("missing required parameter for a-priori mode: power")
        return compute_t2_indep_a_priori(
            d=d,
            alpha=alpha,
            power=power,
            ratio=ratio,
            tails=tails,
        )
    if mode == "post-hoc":
        if n1 is None or n2 is None:
            raise PowerAnalysisError("missing required parameters for post-hoc mode: n1 and n2")
        return compute_t2_indep_post_hoc(
            d=d,
            alpha=alpha,
            n1=n1,
            n2=n2,
            tails=tails,
        )
    raise PowerAnalysisError(f"unsupported mode '{mode}'; expected 'a-priori' or 'post-hoc'")
