"""statpower: Clean-room statistical power analysis engine, CLI, MCP server, and clinical agent."""

__version__ = "1.0.0"

from .engine import (
    PowerAnalysisError,
    PowerResult,
    calculate,
    compute_t2_indep_a_priori,
    compute_t2_indep_post_hoc,
)

__all__ = [
    "__version__",
    "PowerAnalysisError",
    "PowerResult",
    "calculate",
    "compute_t2_indep_a_priori",
    "compute_t2_indep_post_hoc",
]
