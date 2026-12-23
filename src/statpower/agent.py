"""Clinical AI Agent layer (Turkish/English natural language -> MCP tool call).

Architectural rule:
- The agent NEVER computes sample size, power, critical t, df, or ncp itself.
- Every numerical answer comes strictly from the MCP server (`statpower.mcp_server`),
  which in turn delegates to `statpower.engine`.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from .classifier import ClassificationResult, classify_question
from .mcp_server import StdioMCPClient


@dataclass
class AgentResponse:
    question: str
    classification: Dict[str, Any]
    status: str  # "ok" | "clarification_needed" | "unsupported_family" | "error"
    answer_tr: str
    extracted_params: Optional[Dict[str, Any]]
    tool_result: Optional[Dict[str, Any]]
    latency_ms: float
    estimated_tokens: int


def extract_t2_indep_params(question: str) -> Dict[str, Any]:
    """Extract statistical parameters from a Turkish or English clinical question."""
    q = question.replace("İ", "i").replace("I", "ı").lower().replace(",", ".")

    # Mode detection: post-hoc if explicit n1/n2 or "güç kaçtır / achieved power / post-hoc"
    is_post_hoc = bool(
        re.search(r"\b(post[\s-]?hoc|elde\s+edilen\s+güç|gücü\s+nedir|gücü\s+kaç|achieved\s+power|what\s+is\s+the\s+power)\b", q)
    )
    mode = "post-hoc" if is_post_hoc else "a-priori"

    # Tails
    tails = 1 if re.search(r"\b(tek\s+yönlü|one[\s-]?tailed|1[\s-]?tailed|tek\s+kuyruk)\b", q) else 2

    # Effect size d
    d_match = re.search(r"(?:cohen(?:'s|’in)?\s*d|etki\s+büyüklüğü(?:\s*d)?|effect\s+size(?:\s*d)?|\bd)\s*(?:=|değeri)?\s*([0-9]+(?:\.[0-9]+)?)", q)
    if d_match:
        d = float(d_match.group(1))
    elif re.search(r"\b(küçük\s+etki|small\s+effect)\b", q):
        d = 0.2
    elif re.search(r"\b(orta\s+etki|medium\s+effect)\b", q):
        d = 0.5
    elif re.search(r"\b(büyük\s+etki|large\s+effect)\b", q):
        d = 0.8
    else:
        d = 0.5

    # Alpha
    alpha_match = re.search(r"(?:alpha|alfa|α|anlamlılık(?:\s+düzeyi)?)\s*(?:=|düzeyi)?\s*(?:%|yüzde\s*)?([0-9]+(?:\.[0-9]+)?)", q)
    if alpha_match:
        alpha = float(alpha_match.group(1))
        if alpha > 1.0:
            alpha = alpha / 100.0
    else:
        alpha = 0.05

    params: Dict[str, Any] = {
        "test": "t2-indep",
        "mode": mode,
        "tails": tails,
        "d": d,
        "alpha": alpha,
    }

    if mode == "a-priori":
        # Power (e.g. %80, %95, 0.80, power=0.90)
        pwr_match = re.search(
            r"(?:güç|power|1\s*-\s*β)\s*(?:=|hedefi)?\s*%?([0-9]+(?:\.[0-9]+)?)|%([0-9]+(?:\.[0-9]+)?)\s*(?:güç|istatistiksel\s+güç|power)",
            q,
        )
        if pwr_match:
            raw = float(pwr_match.group(1) or pwr_match.group(2))
            power = raw / 100.0 if raw > 1.0 else raw
        else:
            power = 0.80

        # Allocation ratio (e.g. 2:1, ratio=2, 1:2, iki katı)
        ratio = 1.0
        ratio_colon = re.search(r"(?:oran|ratio)[^0-9]*([0-9]+(?:\.[0-9]+)?)\s*:\s*([0-9]+(?:\.[0-9]+)?)", q)
        ratio_eq = re.search(r"(?:ratio|oran)\s*=\s*([0-9]+(?:\.[0-9]+)?)", q)
        if ratio_colon:
            a_val, b_val = float(ratio_colon.group(1)), float(ratio_colon.group(2))
            ratio = a_val / b_val if b_val > 0 else 1.0
        elif ratio_eq:
            ratio = float(ratio_eq.group(1))
        elif re.search(r"\b(iki\s+katı|2\s+katı|twice\s+as\s+many)\b", q):
            ratio = 2.0

        params["power"] = power
        params["ratio"] = ratio
    else:
        n1_m = re.search(r"\bn1\s*=\s*([0-9]+)", q)
        n2_m = re.search(r"\bn2\s*=\s*([0-9]+)", q)
        each_m = re.search(r"(?:her\s+grupta|grup\s+başına|per\s+group|each\s+group)[^0-9]*([0-9]+)", q)
        if n1_m and n2_m:
            params["n1"] = int(n1_m.group(1))
            params["n2"] = int(n2_m.group(1))
        elif each_m:
            n_each = int(each_m.group(1))
            params["n1"] = n_each
            params["n2"] = n_each
        else:
            params["n1"] = 50
            params["n2"] = 50

    return params


def _estimate_tokens(text_in: str, tool_args: Dict[str, Any], tool_out: Dict[str, Any], text_out: str) -> int:
    """Approximate token count (~4 chars/token) for MCP vs GUI comparison."""
    total_chars = (
        len(text_in)
        + len(json.dumps(tool_args, ensure_ascii=False))
        + len(json.dumps(tool_out, ensure_ascii=False))
        + len(text_out)
        + 260  # compact MCP tool schema overhead
    )
    return max(1, total_chars // 4)


class ClinicalPowerAgent:
    """Agent that translates clinical questions into MCP tool calls."""

    def __init__(self, log_path: Optional[Path] = None) -> None:
        self.log_path = log_path
        self._client = StdioMCPClient()
        self._started = False

    def __enter__(self) -> "ClinicalPowerAgent":
        self._client.start()
        self._started = True
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def close(self) -> None:
        if self._started:
            self._client.close()
            self._started = False

    def _write_log(self, entry: Dict[str, Any]) -> None:
        if self.log_path is None:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def ask(self, question: str) -> AgentResponse:
        t0 = time.perf_counter()
        cls: ClassificationResult = classify_question(question)

        if cls.needs_clarification:
            elapsed = (time.perf_counter() - t0) * 1000.0
            msg = (
                f"Sorunuzda test ailesi netleştirilmeden hesap yapmıyorum "
                f"(tahmin: `{cls.label}`, güven: {cls.confidence:.2f}). "
                f"Lütfen bağımsız iki grup ortalaması (`t2-indep`), eşleştirilmiş ölçüm (`t-paired`) "
                f"veya çoklu grup/oran tasarımından hangisini planladığınızı belirtin."
            )
            resp = AgentResponse(
                question=question,
                classification=asdict(cls),
                status="clarification_needed",
                answer_tr=msg,
                extracted_params=None,
                tool_result=None,
                latency_ms=round(elapsed, 2),
                estimated_tokens=max(1, (len(question) + len(msg) + 180) // 4),
            )
            self._write_log({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "question": question,
                "classification": asdict(cls),
                "tool_called": None,
                "status": resp.status,
                "latency_ms": resp.latency_ms,
                "estimated_tokens": resp.estimated_tokens,
            })
            return resp

        if cls.label != "t2-indep":
            elapsed = (time.perf_counter() - t0) * 1000.0
            msg = (
                f"Bu soru `{cls.label}` test ailesine ait görünüyor (güven: {cls.confidence:.2f}). "
                f"Bu MCP sunucusu şu anda yalnızca bağımsız iki örneklem t-testi (`t2-indep`) "
                f"motorunu desteklemektedir."
            )
            resp = AgentResponse(
                question=question,
                classification=asdict(cls),
                status="unsupported_family",
                answer_tr=msg,
                extracted_params=None,
                tool_result=None,
                latency_ms=round(elapsed, 2),
                estimated_tokens=max(1, (len(question) + len(msg) + 180) // 4),
            )
            self._write_log({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "question": question,
                "classification": asdict(cls),
                "tool_called": None,
                "status": resp.status,
                "latency_ms": resp.latency_ms,
                "estimated_tokens": resp.estimated_tokens,
            })
            return resp

        params = extract_t2_indep_params(question)
        mcp_res = self._client.call_tool("power_calculate", params)
        structured = mcp_res.get("structuredContent", {})
        is_err = bool(mcp_res.get("isError", False))
        elapsed = (time.perf_counter() - t0) * 1000.0

        if is_err:
            answer_tr = f"Parametre doğrulama hatası: {structured.get('error', 'bilinmeyen hata')}"
            status = "error"
        elif params["mode"] == "a-priori":
            answer_tr = (
                f"Bağımsız iki örneklem t-testi (a-priori, {params['tails']} yönlü, "
                f"d={params['d']}, α={params['alpha']}, hedef güç={params['power']}, "
                f"oran={params['ratio']}) için gereken örneklem büyüklüğü: "
                f"Grup 1 (n1) = {structured['n1']}, Grup 2 (n2) = {structured['n2']}, "
                f"Toplam N = {structured['n_total']} "
                f"(gerçekleşen güç = {structured['actual_power']}, "
                f"kritik t = {structured['critical']}, df = {structured['df']}, "
                f"δ = {structured['ncp']})."
            )
            status = "ok"
        else:
            answer_tr = (
                f"Bağımsız iki örneklem t-testi (post-hoc, {params['tails']} yönlü, "
                f"n1={structured['n1']}, n2={structured['n2']}, d={params['d']}, "
                f"α={params['alpha']}) için elde edilen istatistiksel güç = "
                f"{structured['actual_power']} "
                f"(kritik t = {structured['critical']}, df = {structured['df']}, "
                f"δ = {structured['ncp']})."
            )
            status = "ok"

        est_tokens = _estimate_tokens(question, params, structured, answer_tr)
        resp = AgentResponse(
            question=question,
            classification=asdict(cls),
            status=status,
            answer_tr=answer_tr,
            extracted_params=params,
            tool_result=structured,
            latency_ms=round(elapsed, 2),
            estimated_tokens=est_tokens,
        )
        self._write_log({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "question": question,
            "classification": asdict(cls),
            "tool_called": "power_calculate",
            "tool_arguments": params,
            "tool_result": structured,
            "status": status,
            "latency_ms": resp.latency_ms,
            "estimated_tokens": est_tokens,
        })
        return resp
