# HALLUCINATIONS.md — Halüsinasyon ve Hata Günlüğü

Bu belge, geliştirme ve inceleme sürecinde ajanın yanlış varsaydığı davranışları, bu hataların nasıl tespit edildiğini ve hangi testlerle kalıcı olarak yakalandığını kaydeder.

---

## H-01: Normal Yaklaşım ($z$-dağılımı) ile `a-priori` $N$ Hesabı

- **Ajanın Yanlış Çıkarımı (`[AJAN-01]`):**
  Ajan, $n_1^*$ bulmak için kapalı formül $n_1 \approx \frac{(1 + 1/r)(z_{1-\alpha/2} + z_{1-\beta})^2}{d^2}$ yaklaşıklığını kullanıp yukarı yuvarlamanın G\*Power ile eşleşeceğini varsaydı.
- **Nasıl Fark Edildi?**
  Diferansiyel test vektörleri çalıştırıldığında özellikle büyük etki büyüklüğü / küçük örneklem durumlarında (ör. `d=1.0, alpha=0.05, power=0.80, tails=2`) normal yaklaşım `n1=16` üretirken, gerçek merkezsiz *t* dağılımı ve G\*Power `n1=17` üretti (`actual_power(16,16) = 0.7814 < 0.80`).
- **Yakalanan Test:**
  `tests/test_differential.py::TestDifferentialVectors::test_core_30_oracle_vectors` ve `tests/test_engine.py::TestEngine::test_small_sample_exact_nct`.
- **Düzeltme:**
  Kapalı normal yaklaşım yalnızca başlangıç tahmini olarak bırakıldı; gerçek çözüm tam merkezsiz *t* dağılımı (`scipy.stats.nct`) üzerinde üstel braketleme + Brent kök bulucu + tamsayı doğrulama döngüsü ile değiştirildi (`LEDGER.md#REA-01`, `REA-08`).

---

## H-02: İki Yönlü Güç Hesabında Alt Kuyruk Teriminin İhmal Edilmesi

- **Ajanın Yanlış Çıkarımı (`[AJAN-02]`):**
  Ajan, iki yönlü testte $\delta > 0$ olduğu için $F_{\text{nct}}(-t_{\text{crit}};\; \text{df}, \delta) \approx 0$ diyerek gücü yalnızca `1 - nct.cdf(t_crit, df, ncp)` olarak yazdı.
- **Nasıl Fark Edildi?**
  Sınır değer testlerinde `d=0.05, n1=10, n2=10, alpha=0.05, tails=2` çalıştırıldığında:
  - Tek kuyruk terimli yanlış formül: `actual_power = 0.0299` (< $\alpha$!)
  - İki kuyruklu tam formül (`1 - cdf(t_crit) + cdf(-t_crit)`): `actual_power = 0.0513` ($\ge \alpha$, G\*Power ile birebir aynı).
- **Yakalanan Test:**
  `tests/test_engine.py::TestEngine::test_two_tailed_lower_tail_included` ve `tests/test_differential.py::TestDifferentialVectors::test_boundary_vectors`.
- **Düzeltme:**
  İki yönlü güç formülüne `+ stats.nct.cdf(-crit, df, ncp)` terimi eklendi (`LEDGER.md#REA-04`).

---

## H-03: Eşit Olmayan Oranda (`ratio != 1`) Bağımsız `ceil` Yuvarlamasının Fazla Denek Üretmesi

- **Ajanın Yanlış Çıkarımı:**
  Ajan ilk iterasyonda `n1 = ceil(n1_star)` ve `n2 = ceil(ratio * n1_star)` şeklinde iki grubu bağımsız olarak yukarı yuvarladı.
- **Nasıl Fark Edildi?**
  `ratio=2` ve `ratio=0.5` oranlı 500+ diferansiyel vektörde bazı durumlarda `n1` yukarı yuvarlandığında `n2 = round(ratio * n1)` zaten hedef gücü sağlarken, bağımsız `ceil` `n2`'yi gereksiz yere 1 fazla artırıyor veya `ratio` hedefinden sapıyordu.
- **Yakalanan Test:**
  `tests/test_differential.py::TestDifferentialVectors::test_unequal_ratio_vectors`.
- **Düzeltme:**
  `n2 = max(2, round(ratio * n1))` bağımlı oranı korunarak tamsayı arama döngüsü eklendi (`LEDGER.md#REA-03`).
