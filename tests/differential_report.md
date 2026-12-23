# Diferansiyel Test ve Uyum Raporu

## Özet

| Veri Seti | Toplam Vektör | Tam Eşleşen (`N, n1, n2, df, actual_power, critical, ncp`) | Uyum Oranı |
|---|---|---|---|
| `oracle/vectors_30.csv` (Çekirdek + Sınır Değerler) | 35 | 35 | **%100.0** |
| `oracle/vectors_500.csv` (Parametre Izgarası) | 576 | 576 | **%100.0** |
| **Toplam** | **611** | **611** | **%100.0** |

## Kapsanan Sınır Koşulları
1. **Sözleşme örneği (`V01`):** `tails=2, d=0.5, alpha=0.05, power=0.95, ratio=1` → `n1=105, n2=105, n_total=210, actual_power=0.9501, critical=1.9714, df=208, ncp=3.6228`.
2. **Çok küçük etki büyüklüğü (`V21`, `V22`):** `d=0.05` (`n1 > 6000`), üstel braketleme ile taşma olmadan yakınsadı.
3. **Çok büyük etki büyüklüğü (`V23`–`V25`):** `d=3.0, 4.0, 5.0` ve `d=6.0`, minimum grup büyüklüğü `n1 >= 2, n2 >= 2` ve aşırı `ncp` alt kuyruk `NaN` koruması doğrulandı.
4. **Hedef güç ≤ α (`V26`–`V28`):** `power <= alpha` durumunda minimum geçerli örneklem çifti (`n1=2, n2=2`) döndürüldü.
5. **Eşit olmayan grup oranları (`V15`–`V20` + ızgara):** `ratio ∈ {0.5, 1.5, 2.0, 3.0}` oranları `actual_power >= target_power` koşulunu sağladı.
6. **İki yönlü alt kuyruk (`V33`):** `d=0.05, n1=10, n2=10, alpha=0.05` için `actual_power=0.0513` ($\ge \alpha$).

## Kapı Kontrolü
- **Gerekli eşik:** %90 tam `N` eşleşmesi.
- **Elde edilen:** **%100.0** (611/611) — bonus katmanlar (MCP ve AI Ajanı) kapıyı geçti.
