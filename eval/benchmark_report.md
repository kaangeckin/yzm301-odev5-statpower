# AI Ajanı Değerlendirme ve Token Karşılaştırma Raporu

## 1. 10 Soruluk Klinik Değerlendirme Sonuçları (TR & EN)

| ID | Beklenen Aile | TR Tahmin (Güven) | EN Tahmin (Güven) | Motor Çıktısı (MCP) | MCP Token | MCP Süre |
|---|---|---|---|---|---|---|
| Q01 | `t2-indep` | `t2-indep` (0.96) | `t2-indep` (0.80) | N=210 (PASS) | 237 | 15.96 ms |
| Q02 | `t2-indep` | `t2-indep` (0.96) | `t2-indep` (0.96) | N=128 (PASS) | 225 | 12.56 ms |
| Q03 | `t2-indep` | `t2-indep` (0.90) | `t2-indep` (0.96) | N=102 (PASS) | 228 | 8.51 ms |
| Q04 | `t2-indep` | `t2-indep` (0.96) | `t2-indep` (0.96) | N=144 (PASS) | 231 | 13.13 ms |
| Q05 | `t2-indep` | `t2-indep` (0.96) | `t2-indep` (0.96) | N=788 (PASS) | 217 | 11.62 ms |
| Q06 | `t2-indep` | `t2-indep` (0.96) | `t2-indep` (0.65) | power=0.8015 (PASS) | 201 | 2.51 ms |
| Q07 | `t-paired` | `t-paired` (0.85) | `t-paired` (0.85) | — | 119 | 0.23 ms |
| Q08 | `anova-oneway` | `anova-oneway` (0.88) | `anova-oneway` (0.88) | — | 115 | 0.13 ms |
| Q09 | `chi2-contingency` | `chi2-contingency` (0.88) | `chi2-contingency` (0.88) | — | 113 | 0.12 ms |
| Q10 | `unsupported` | `unsupported` (0.90) | `unsupported` (0.90) | — | 137 | 0.12 ms |

### Özet Metrikler
- **Türkçe (TR) test ailesi doğruluğu:** 10/10 (**%100.0**)
- **İngilizce (EN) test ailesi doğruluğu:** 10/10 (**%100.0**)
- **t2-indep sayısal tam eşleşme (MCP motoru):** 6/6 (**%100.0**)
- **Ajan tarafından doğrudan hesaplanan sayı:** **0** (tüm sayılar MCP üzerinden `statpower.engine` motorundan geldi).

## 2. Güven Kalibrasyonu (Sistem 1 Sınıflandırıcı)
- **high (>=0.85)**: 10/10 doğru (**%100.0**)
- **mid (0.75-0.85)**: 0 örnek
- **low (<0.75)**: 0 örnek

## 3. MCP vs GUI (Ekran Görüntüsü) Karşılaştırması

| Metrik | MCP + `statpower` Motoru (Ölçülen) | GUI + Ekran Görüntüsü Ajanı (Referans) | Kazanç |
|---|---|---|---|
| **Soru başı ortalama token** | **182 token** | ~6800 token | **%97.3 tasarruf** |
| **Soru başı ortalama süre** | **6.49 ms** | ~16500 ms | **~2543x daha hızlı** |
| **Sayısal doğruluk (`t2-indep`)** | **%100.0** | ~%85–90 (tıklama/OCR hatası riski) | Deterministik |
| **Araç çağrı kayıtları** | `eval/tool_call_logs.jsonl` | Ekran görüntüsü yığını | Denetlenebilir JSONL |
