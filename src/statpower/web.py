"""Lightweight local Web UI for statpower (calls engine.py & ClinicalPowerAgent).

Zero external web dependencies (Python stdlib http.server).
Run: python -m statpower.web
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict

from .agent import ClinicalPowerAgent
from .engine import PowerAnalysisError, calculate

HTML_PAGE = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>statpower — YZM301 Ödev 5</title>
<style>
  :root {
    --bg: #0b1020;
    --panel: #121a30;
    --panel-2: #182340;
    --border: #263459;
    --text: #e8eefc;
    --muted: #93a4cc;
    --accent: #6366f1;
    --accent-2: #22d3ee;
    --ok: #10b981;
    --err: #f43f5e;
    --radius: 14px;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
    background: radial-gradient(circle at 15% 10%, #1b2550 0%, var(--bg) 55%);
    color: var(--text);
    min-height: 100vh;
  }
  .wrap { max-width: 1120px; margin: 0 auto; padding: 28px 20px 60px; }
  header {
    display: flex; align-items: center; justify-content: space-between;
    flex-wrap: wrap; gap: 14px; margin-bottom: 26px;
    padding-bottom: 18px; border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo {
    width: 42px; height: 42px; border-radius: 12px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    display: grid; place-items: center; font-weight: 800; font-size: 18px; color: #081022;
  }
  h1 { margin: 0; font-size: 22px; letter-spacing: -0.02em; }
  .subtitle { color: var(--muted); font-size: 13px; margin-top: 2px; }
  .badges { display: flex; gap: 8px; flex-wrap: wrap; }
  .badge {
    font-size: 12px; padding: 5px 10px; border-radius: 999px;
    background: rgba(99,102,241,0.16); border: 1px solid rgba(99,102,241,0.4); color: #c7d2fe;
  }
  .badge.ok { background: rgba(16,185,129,0.14); border-color: rgba(16,185,129,0.4); color: #a7f3d0; }
  .grid { display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 20px; }
  @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
  .card {
    background: rgba(18, 26, 48, 0.9);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
  }
  .card h2 { margin: 0 0 6px; font-size: 16px; }
  .card p.desc { margin: 0 0 16px; color: var(--muted); font-size: 13px; }
  .tabs { display: flex; gap: 8px; margin-bottom: 16px; }
  .tab {
    flex: 1; padding: 9px 12px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--panel-2); color: var(--muted); cursor: pointer; font-weight: 600;
  }
  .tab.active {
    background: linear-gradient(135deg, rgba(99,102,241,0.28), rgba(34,211,238,0.16));
    border-color: var(--accent); color: var(--text);
  }
  .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
  input, select, textarea {
    width: 100%; padding: 10px 12px; border-radius: 10px;
    border: 1px solid var(--border); background: #0d1428; color: var(--text);
    font-size: 14px; outline: none;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--accent-2); }
  textarea { min-height: 86px; resize: vertical; font-family: inherit; }
  .btn {
    margin-top: 14px; width: 100%; padding: 11px 16px; border: none; border-radius: 10px;
    background: linear-gradient(135deg, var(--accent), #4f46e5);
    color: white; font-weight: 700; font-size: 14px; cursor: pointer;
  }
  .btn:hover { filter: brightness(1.08); }
  .kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 16px; }
  .kpi {
    background: #0d1428; border: 1px solid var(--border); border-radius: 12px; padding: 12px;
  }
  .kpi .k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi .v { font-size: 22px; font-weight: 800; margin-top: 4px; color: var(--accent-2); }
  pre {
    margin: 12px 0 0; padding: 12px; border-radius: 10px;
    background: #070b16; border: 1px solid var(--border);
    font-size: 12px; color: #cbd5e1; overflow-x: auto; white-space: pre-wrap;
  }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .chip {
    font-size: 12px; padding: 5px 10px; border-radius: 999px; cursor: pointer;
    background: var(--panel-2); border: 1px solid var(--border); color: #cbd5e1;
  }
  .chip:hover { border-color: var(--accent-2); color: white; }
  .answer-box {
    margin-top: 14px; padding: 14px; border-radius: 12px;
    background: rgba(16,185,129,0.08); border: 1px solid rgba(16,185,129,0.35);
    font-size: 14px; line-height: 1.55;
  }
  .answer-box.err {
    background: rgba(244,63,94,0.1); border-color: rgba(244,63,94,0.45); color: #fecdd3;
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <div class="logo">SP</div>
      <div>
        <h1>statpower</h1>
        <div class="subtitle">YZM301 · Ödev 5 — Clean-Room Power Engine, CLI, MCP &amp; Klinik AI Ajanı</div>
      </div>
    </div>
    <div class="badges">
      <span class="badge ok">611/611 Diferansiyel Test (%100)</span>
      <span class="badge">CLI + MCP + AI Ajanı</span>
      <span class="badge">t2-indep</span>
    </div>
  </header>

  <div class="grid">
    <section class="card">
      <h2>1. İstatistiksel Güç &amp; Örneklem Hesaplayıcı (Motor)</h2>
      <p class="desc">CLI (<code>gpower-clone</code>) ve MCP sunucusu ile birebir aynı <code>engine.py</code> motorunu çağırır.</p>

      <div class="tabs">
        <button class="tab active" id="tab-apriori" onclick="setMode('a-priori')">A Priori (N Hesapla)</button>
        <button class="tab" id="tab-posthoc" onclick="setMode('post-hoc')">Post Hoc (Güç Hesapla)</button>
      </div>

      <div class="form-grid">
        <div>
          <label>Kuyruk (tails)</label>
          <select id="tails">
            <option value="2" selected>2 — İki yönlü (Two-tailed)</option>
            <option value="1">1 — Tek yönlü (One-tailed)</option>
          </select>
        </div>
        <div>
          <label>Etki Büyüklüğü (Cohen's d)</label>
          <input id="d" type="number" step="0.05" value="0.5" />
        </div>
        <div>
          <label>Anlamlılık Düzeyi (α)</label>
          <input id="alpha" type="number" step="0.01" value="0.05" />
        </div>
        <div id="wrap-power">
          <label>Hedef Güç (1 - β)</label>
          <input id="power" type="number" step="0.05" value="0.95" />
        </div>
        <div id="wrap-ratio">
          <label>Grup Oranı (N2 / N1)</label>
          <input id="ratio" type="number" step="0.5" value="1" />
        </div>
        <div id="wrap-n1" style="display:none;">
          <label>Grup 1 (n1)</label>
          <input id="n1" type="number" value="105" />
        </div>
        <div id="wrap-n2" style="display:none;">
          <label>Grup 2 (n2)</label>
          <input id="n2" type="number" value="105" />
        </div>
      </div>

      <button class="btn" onclick="runCalc()">Hesapla (engine.py)</button>

      <div id="calc-err" class="answer-box err" style="display:none;"></div>

      <div class="kpis" id="kpis">
        <div class="kpi"><div class="k">n1 / n2</div><div class="v" id="k-n12">105 / 105</div></div>
        <div class="kpi"><div class="k">Toplam N</div><div class="v" id="k-ntot">210</div></div>
        <div class="kpi"><div class="k">Actual Power</div><div class="v" id="k-pwr">0.9501</div></div>
        <div class="kpi"><div class="k">Critical t</div><div class="v" id="k-crit">1.9714</div></div>
        <div class="kpi"><div class="k">df</div><div class="v" id="k-df">208</div></div>
        <div class="kpi"><div class="k">NCP (δ)</div><div class="v" id="k-ncp">3.6228</div></div>
      </div>

      <pre id="cli-preview">gpower-clone --test t2-indep --mode a-priori --tails 2 --d 0.5 --alpha 0.05 --power 0.95 --ratio 1</pre>
      <pre id="json-out">{"n1":105,"n2":105,"n_total":210,"actual_power":0.9501,"critical":1.9714,"df":208,"ncp":3.6228}</pre>
    </section>

    <section class="card">
      <h2>2. Klinik AI Ajanı (Türkçe → MCP)</h2>
      <p class="desc">Doğal dildeki klinik soruyu Sistem-1 sınıflandırıcı ile ayırır, sayıları asla kendisi üretmez; doğrudan MCP sunucusundan alır.</p>

      <div class="chips">
        <span class="chip" onclick="fillQ('İlaç ve plasebo gruplarını iki bağımsız örneklem t-testi ile karşılaştıracağız. İki yönlü, d=0.5, alpha=0.05, %95 güç için kaç hasta gerekir?')">Örnek 1: İlaç vs Plasebo (%95)</span>
        <span class="chip" onclick="fillQ('Tedavi ve kontrol grubu iki bağımsız grup, oran 2:1, d=0.5, alpha=0.05 ve %80 güç için n1 ve n2 kaç olmalı?')">Örnek 2: 2:1 Oran</span>
        <span class="chip" onclick="fillQ('Üç tedavi kolu arasındaki ağrı skorunu tek yönlü ANOVA ile karşılaştıracağız, kaç hasta gerekir?')">Örnek 3: ANOVA (Uyarı)</span>
      </div>

      <label>Klinik Araştırma Sorunuz</label>
      <textarea id="question">İlaç ve plasebo gruplarını iki bağımsız örneklem t-testi ile karşılaştıracağız. İki yönlü, d=0.5, alpha=0.05, %95 güç için kaç hasta gerekir?</textarea>
      <button class="btn" onclick="runAgent()">MCP Üzerinden Ajanı Çalıştır</button>

      <div id="agent-out" class="answer-box" style="display:none;"></div>
      <pre id="agent-meta" style="display:none;"></pre>
    </section>
  </div>
</div>

<script>
let currentMode = "a-priori";

function setMode(mode) {
  currentMode = mode;
  document.getElementById("tab-apriori").classList.toggle("active", mode === "a-priori");
  document.getElementById("tab-posthoc").classList.toggle("active", mode === "post-hoc");
  document.getElementById("wrap-power").style.display = mode === "a-priori" ? "block" : "none";
  document.getElementById("wrap-ratio").style.display = mode === "a-priori" ? "block" : "none";
  document.getElementById("wrap-n1").style.display = mode === "post-hoc" ? "block" : "none";
  document.getElementById("wrap-n2").style.display = mode === "post-hoc" ? "block" : "none";
}

function fillQ(text) {
  document.getElementById("question").value = text;
}

async function runCalc() {
  const payload = {
    test: "t2-indep",
    mode: currentMode,
    tails: parseInt(document.getElementById("tails").value, 10),
    d: parseFloat(document.getElementById("d").value),
    alpha: parseFloat(document.getElementById("alpha").value),
  };
  let cli = `gpower-clone --test t2-indep --mode ${currentMode} --tails ${payload.tails} --d ${payload.d} --alpha ${payload.alpha}`;
  if (currentMode === "a-priori") {
    payload.power = parseFloat(document.getElementById("power").value);
    payload.ratio = parseFloat(document.getElementById("ratio").value);
    cli += ` --power ${payload.power} --ratio ${payload.ratio}`;
  } else {
    payload.n1 = parseInt(document.getElementById("n1").value, 10);
    payload.n2 = parseInt(document.getElementById("n2").value, 10);
    cli += ` --n1 ${payload.n1} --n2 ${payload.n2}`;
  }
  document.getElementById("cli-preview").textContent = cli;

  const res = await fetch("/api/calculate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById("json-out").textContent = JSON.stringify(data);
  const errEl = document.getElementById("calc-err");
  if (!res.ok || data.error) {
    errEl.style.display = "block";
    errEl.textContent = "Hata: " + (data.error || "Bilinmeyen hata");
    return;
  }
  errEl.style.display = "none";
  document.getElementById("k-n12").textContent = `${data.n1} / ${data.n2}`;
  document.getElementById("k-ntot").textContent = data.n_total;
  document.getElementById("k-pwr").textContent = data.actual_power;
  document.getElementById("k-crit").textContent = data.critical;
  document.getElementById("k-df").textContent = data.df;
  document.getElementById("k-ncp").textContent = data.ncp;
}

async function runAgent() {
  const question = document.getElementById("question").value.trim();
  const outEl = document.getElementById("agent-out");
  const metaEl = document.getElementById("agent-meta");
  outEl.style.display = "block";
  outEl.className = "answer-box";
  outEl.textContent = "MCP sunucusuna soruluyor...";

  const res = await fetch("/api/agent", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await res.json();
  outEl.textContent = data.answer_tr;
  if (data.status !== "ok") outEl.className = "answer-box err";
  metaEl.style.display = "block";
  metaEl.textContent = JSON.stringify({
    classification: data.classification,
    extracted_params: data.extracted_params,
    tool_result: data.tool_result,
    latency_ms: data.latency_ms,
    estimated_tokens: data.estimated_tokens,
  }, null, 2);
}
</script>
</body>
</html>
"""


class StatPowerHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        if self.path == "/api/calculate":
            try:
                res = calculate(
                    test=body.get("test", "t2-indep"),
                    mode=body.get("mode", "a-priori"),
                    tails=int(body.get("tails", 2)),
                    d=body.get("d"),
                    alpha=body.get("alpha"),
                    power=body.get("power"),
                    ratio=float(body.get("ratio", 1.0)),
                    n1=body.get("n1"),
                    n2=body.get("n2"),
                )
                self._send_json(200, res.to_dict())
            except (PowerAnalysisError, ValueError, TypeError) as exc:
                self._send_json(400, {"error": str(exc)})
            return

        if self.path == "/api/agent":
            question = str(body.get("question", ""))
            with ClinicalPowerAgent() as agent:
                resp = agent.ask(question)
            self._send_json(
                200,
                {
                    "status": resp.status,
                    "classification": resp.classification,
                    "answer_tr": resp.answer_tr,
                    "extracted_params": resp.extracted_params,
                    "tool_result": resp.tool_result,
                    "latency_ms": resp.latency_ms,
                    "estimated_tokens": resp.estimated_tokens,
                },
            )
            return

        self._send_json(404, {"error": "Not found"})

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass


def main() -> None:
    port = int(os.environ.get("PORT", "8055"))
    server = ThreadingHTTPServer(("127.0.0.1", port), StatPowerHandler)
    print(f"statpower Web UI running at http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
