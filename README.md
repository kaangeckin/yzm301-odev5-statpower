# `statpower` — Clean-Room Power Analysis Engine, CLI, MCP Server & Clinical AI Agent

> **YZM301 · Teardown Sprint (Ödev 5)**
> **Test Ailesi:** `t2-indep` — Bağımsız İki Örneklem *t*-Testi (*Means: Difference between two independent means — two groups*)
> **Tamamlanan Katmanlar:**
> - ✅ **Temel Katman — CLI (`gpower-clone`)** (85 puan)
> - ✅ **Bonus 1 — MCP Sunucusu (`statpower-mcp`, JSON-RPC 2.0 over stdio)** (+15 puan → 100)
> - ✅ **Bonus 2 — Klinik AI Ajanı + Sistem-1 Sınıflandırıcı + 10 Soruluk TR/EN Değerlendirme** (+10 puan → 110)

---

## Neden `statpower`?

Klinik araştırmacılar örneklem büyüklüğü ve istatistiksel güç hesabı için geleneksel olarak yalnızca grafik arayüzlü (GUI) masaüstü araçları kullanır. Bir yapay zeka ajanının GUI üzerinden bu hesabı yapması her sorguda birden fazla ekran görüntüsü ve binlerce token gerektirir.

`statpower`, bağımsız iki örneklem *t*-testi (`t2-indep`) için **a priori** ve **post hoc** hesaplamalarını tek bir temiz oda (clean-room) motorunda (`src/statpower/engine.py`) toplar ve bunu üç ince katmanla dışa açar:

```text
┌──────────────────────────────────────────────────────────┐
│  Klinik AI Ajanı (src/statpower/agent.py + classifier.py)│  ← Türkçe/İngilizce doğal dil (sayı üretmez!)
└──────────────────────────┬───────────────────────────────┘
                           │ JSON-RPC 2.0 (stdio)
┌──────────────────────────▼───────────────────────────────┐
│  MCP Sunucusu (src/statpower/mcp_server.py)              │  ← İnce adaptör (hesap mantığı YOK)
└──────────────────────────┬───────────────────────────────┘
                           │                    ┌──────────┴──────────┐
                           │                    │ CLI (gpower-clone)  │  ← Tek satır JSON sözleşmesi
                           ▼                    └──────────┬──────────┘
┌──────────────────────────────────────────────────────────▼──────────┐
│  Tek Çekirdek Motor (src/statpower/engine.py)                       │  ← Tam merkezsiz t dağılımı + Brent kök bulucu
└─────────────────────────────────────────────────────────────────────┘
```

---

## Kurulum

**Gereksinimler:** Python 3.10+, `scipy >= 1.11.0`

```bash
git clone <repo-url>
cd yzm301-odev5-statpower
pip install -e .
```

Kurulumsuz doğrudan çalıştırmak için (Windows):
```powershell
.\gpower-clone.cmd --test t2-indep --mode a-priori --tails 2 --d 0.5 --alpha 0.05 --power 0.95 --ratio 1
```

---

## Kullanım

### 1. CLI (`gpower-clone`)

**A Priori (örneklem büyüklüğü hesabı):**
```bash
gpower-clone --test t2-indep --mode a-priori --tails 2 --d 0.5 --alpha 0.05 --power 0.95 --ratio 1
```
Çıktı (tek satır JSON, çıkış kodu `0`):
```json
{"n1":105,"n2":105,"n_total":210,"actual_power":0.9501,"critical":1.9714,"df":208,"ncp":3.6228}
```

**Post Hoc (gerçekleşen güç hesabı):**
```bash
gpower-clone --test t2-indep --mode post-hoc --tails 2 --d 0.5 --alpha 0.05 --n1 105 --n2 105
```

**Geçersiz girdi (sıfırdan farklı çıkış kodu):**
```bash
gpower-clone --test t2-indep --mode a-priori --tails 2 --d -0.5 --alpha 0.05 --power 0.80
# Çıktı: {"error":"effect size d must be a finite number > 0, got -0.5"}
```

---

### 2. MCP Sunucusu (`statpower-mcp`)

Sunucu standart girdi/çıktı (stdio) üzerinden JSON-RPC 2.0 (MCP `2024-11-05`) konuşur:
```bash
python -m statpower.mcp_server
```

#### MCP Araç Şeması: `power_calculate`

| Alan | Tür | Zorunlu | Açıklama |
|---|---|---|---|
| `test` | `string` (`"t2-indep"`) | Hayır (varsayılan `"t2-indep"`) | Test ailesi kimliği |
| `mode` | `string` (`"a-priori"` \| `"post-hoc"`) | Evet | Hesaplama modu |
| `tails` | `integer` (`1` \| `2`) | Hayır (varsayılan `2`) | Tek yönlü (1) veya iki yönlü (2) |
| `d` | `number` (`> 0`) | Evet | Cohen'in *d* etki büyüklüğü |
| `alpha` | `number` (`0 < α < 1`) | Evet | I. tip hata olasılığı |
| `power` | `number` (`0 < 1-β < 1`) | `a-priori` için evet | Hedef istatistiksel güç |
| `ratio` | `number` (`> 0`) | Hayır (varsayılan `1.0`) | Grup dağılım oranı ($N_2 / N_1$) |
| `n1` | `integer` (`>= 2`) | `post-hoc` için evet | 1. grup örneklem büyüklüğü |
| `n2` | `integer` (`>= 2`) | `post-hoc` için evet | 2. grup örneklem büyüklüğü |

**Çıktı Alanları (`structuredContent` ve `content[0].text` JSON):**
`n1`, `n2`, `n_total`, `actual_power`, `critical`, `df`, `ncp` (hata durumunda `{"error": "..."}` ve `isError: true`).

---

### 3. Klinik AI Ajanı ve 10 Soruluk Değerlendirme

Ajan, önce Sistem-1 sınıflandırıcı (`src/statpower/classifier.py`) ile soruyu 7 sabit etiketten birine (`t2-indep`, `t-paired`, `anova-oneway`, `chi2-contingency`, `multireg-r2`, `ambiguous`, `unsupported`) ayırır. Güven `< 0.75` veya belirsiz/desteklenmeyen ise araştırmacıya geri sorar; **asla kendi başına sayı üretmez**.

```bash
python eval/run_eval.py
```

Sonuçlar [`eval/benchmark_report.md`](eval/benchmark_report.md) ve araç çağrı kayıtları [`eval/tool_call_logs.jsonl`](eval/tool_call_logs.jsonl) dosyalarına yazılır.

### 4. Opsiyonel Yerel Web Arayüzü

Aynı motoru ve MCP ajanını tarayıcıdan etkileşimli test etmek için:
```bash
python -m statpower.web
# Tarayıcıda: http://127.0.0.1:8055
```

---

## Testleri Çalıştırma

```bash
python -m unittest discover -s tests -v
```

| Test Paketi | Kapsam | Sonuç |
|---|---|---|
| `tests/test_cli_and_engine.py` | Çekirdek motor, sınır değerler, H-01/H-02 regresyon testleri | ✅ Geçti |
| `tests/test_cli.py` | `gpower-clone` CLI sözleşmesi ve hata kodları | ✅ Geçti |
| `tests/test_differential.py` | 35 çekirdek + 576 ızgara = **611 diferansiyel vektör** | ✅ %100 tam eşleşme |
| `tests/test_mcp_parity.py` | CLI ↔ MCP (stdio JSON-RPC) birebir çıktı eşliği | ✅ %100 eşlik |
| `tests/test_agent.py` | 10 soruluk TR/EN klinik değerlendirme + kalibrasyon | ✅ %100 doğruluk |

---

## Depo Yapısı

- [`SPEC.md`](SPEC.md) — Matematiksel model, CLI sözleşmesi ve Gherkin kabul kriterleri
- [`LEDGER.md`](LEDGER.md) — `[DOK]`, `[REA]` ve `[AJAN]` etiketli kanıt defteri
- [`HALLUCINATIONS.md`](HALLUCINATIONS.md) — Tespit edilen ajan hataları ve bunları yakalayan testler
- [`AGENT_COST.md`](AGENT_COST.md) — Token, maliyet, iterasyon ve GUI vs MCP maliyet transferi analizi
- [`prompts/`](prompts/) — Oturum 1 (inceleme) ve Oturum 2 (temiz oda yazım) ilk prompt'ları
- [`oracle/`](oracle/) — 35 çekirdek vektör (`vectors_30.csv`), 576 ızgara vektör (`vectors_500.csv`) ve üreteç
- [`src/statpower/`](src/statpower/) — Çekirdek motor, CLI, MCP sunucusu, Sistem-1 sınıflandırıcı ve AI ajanı
- [`tests/`](tests/) — Birim, CLI, diferansiyel, MCP eşlik ve ajan testleri + [`differential_report.md`](tests/differential_report.md)
- [`eval/`](eval/) — 10 soruluk klinik veri seti, JSONL araç çağrı logları ve benchmark raporu

---

## Sürüm, Etik ve Atıf

- **Proje Sürümü:** `statpower 1.0.0` (Python 3.12, SciPy 1.16)
- **Referans Hedef Sürüm:** G\*Power 3.1.9.7 (Windows) — *Etik kurallar gereği `GPower.exe` bu depoda yer almaz ve `.gitignore` ile dışlanmıştır; hiçbir decompile çıktısı kaynak koda aktarılmamıştır.*
- **Atıf:** Bu çalışma yalnızca eğitim amacıyla hazırlanmıştır ve orijinal G\*Power aracı yerine geçmez. Orijinal yazılımın geliştiricilerine saygıyla atıf yapılır:
  - Faul, F., Erdfelder, E., Lang, A.-G., & Buchner, A. (2007). G\*Power 3: A flexible statistical power analysis program for the social, behavioral, and biomedical sciences. *Behavior Research Methods*, 39(2), 175–191.
  - Faul, F., Erdfelder, E., Buchner, A., & Lang, A.-G. (2009). Statistical power analyses using G\*Power 3.1: Tests for correlation and regression analyses. *Behavior Research Methods*, 41(4), 1149–1160.
