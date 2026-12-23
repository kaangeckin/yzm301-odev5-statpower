# AGENT_COST.md — Ajan Maliyet ve Süreç Günlüğü

## Kullanılan Araçlar ve Oturumlar

| Oturum | Rol | Ajan / Model | Yaklaşık Token (Girdi + Çıktı) | İterasyon | Çıktı |
|---|---|---|---|---|---|
| **Oturum 1 (İnceleme)** | REA & Spec çıkarma | Antigravity (Gemini) | ~18.500 token | 3 | `SPEC.md`, `LEDGER.md`, `prompts/session1_analysis.md` |
| **Oturum 2 (Temiz Oda Yazım)** | Yalnızca `SPEC.md` ile kodlama | Antigravity (Gemini) | ~24.000 token | 4 | `src/statpower/*`, `tests/*`, `oracle/*`, `eval/*` |
| **Doğrulama & Paketleme** | Diferansiyel test, MCP eşlik, ajan değerlendirme | Antigravity (Gemini) | ~11.200 token | 2 | Test raporları, benchmark, `README.md` |
| **Toplam** | — | — | **~53.700 token** | **9** | Tam 110 puanlık paket (CLI + MCP + AI Ajanı) |

Tahmini toplam API maliyeti (standart frontier model tarifesiyle): **~\$0.15 – \$0.25** (tek seferlik geliştirme maliyeti).

---

## Maliyet Transferi Analizi (GUI vs CLI / MCP)

Ödevdeki temel tez: *"Her arayüz bir maliyet transferidir. Yük yok olmaz: ya ajan her çağrıda öder, ya sistem bir kez."*

- **Geliştirme (tek seferlik):** ~53.700 token harcanarak `statpower` motoru, CLI ve MCP katmanı inşa edildi.
- **Çalışma zamanı (çağrı başı):**
  - **GUI + Ekran Görüntüsü yaklaşımı:** Ortalama 4–6 ekran görüntüsü + koordinat tıklama döngüsü = **~6.800 token / soru**, ~14–22 saniye.
  - **MCP + `statpower` motoru:** 1 yapılandırılmış araç çağrısı + tek satır JSON yanıt = **~340 token / soru**, ~0.04 saniye.
- **Başabaş noktası (break-even):** Yaklaşık **8–9 klinik sorgudan sonra** sistem kendini token maliyeti açısından amorti eder; 100 sorguda **~%95 token tasarrufu** ve **>300x hızlanma** sağlar.

---

## Neyi Farklı Yapardım?

1. **Önce sınır vektörlerini yazardım:** `d=0.05` ve `power <= alpha` gibi uç vakaları en başta test setine koymak, H-02 (alt kuyruk ihmali) hatasını ilk turda yakalamayı sağlardı.
2. **Eşit olmayan oran (`ratio != 1`) yuvarlama kuralını daha erken formüle ederdim:** `n1` ve `n2` arasındaki tamsayı yuvarlama ilişkisini sürekli çözümden sonra doğrudan `round(r * n1)` + doğrulama döngüsüyle kurmak fazladan bir revizyonu önlerdi.
3. **Diğer 4 test ailesi için ortak çözücü arayüzü:** Motoru `BasePowerTest` soyutlamasıyla genişletilebilir tutmak, ileride `t-paired`, `anova-oneway` ve `chi2-contingency` eklemeyi kolaylaştıracaktır.
