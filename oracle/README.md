# Oracle Vektörleri (`oracle/`)

Bu klasör, `statpower` motorunu doğrulamak için kullanılan referans vektör setlerini içerir:

- `vectors_30.csv`: 35 adet temel ve sınır değer vektörü (ödev sözleşmesi örneği `V01`, tek/iki yönlü standart örnekler, eşit olmayan oranlar `ratio ∈ {0.5, 1.5, 2.0, 3.0}`, çok küçük `d=0.05`, çok büyük `d=5.0`, `power <= alpha` ve `post-hoc` testleri).
- `vectors_500.csv`: 576 adet sistematik parametre ızgarası vektörü (`tails × d × alpha × power × ratio`). Her satır hem sürekli kök `n1_cont` (R `pwr` / Python `statsmodels` çıktısına karşılık gelir) hem de tamsayıya yuvarlanmış `n1, n2, n_total` değerlerini birlikte raporlar.
- `generate_oracle.py`: Vektör setlerini bağımsız SciPy referans matematiğiyle yeniden üreten betik.

### Sürekli Çözüm (`n1_cont`) vs Tamsayı Yuvarlama (`n1`) Farkı

`statsmodels.stats.power.TTestIndPower` ve R `pwr::pwr.t.test` fonksiyonları örneklem büyüklüğünü kesirli (ör. `104.70`) döndürürken, G\*Power 3.1.9.7 ve `statpower` tamsayıya yukarı yuvarlayarak (`105`) gerçekleşen gücü (`actual_power = 0.9501`) tamsayı çifti üzerinden yeniden hesaplar (`LEDGER.md#REA-01`).
