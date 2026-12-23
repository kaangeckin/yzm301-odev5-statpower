# SPEC.md — `statpower` (`t2-indep` Power Analysis Engine)

## 1. Kapsam ve Amaç

Bu belirtim, bağımsız iki örneklem *t*-testi (`t2-indep`, *Means: Difference between two independent means — two groups*) için **a priori** (örneklem büyüklüğü $n_1, n_2, N$ hesabı) ve **post hoc** (istatistiksel güç $1 - \beta$ hesabı) motorunun temiz oda (clean-room) kurallarıyla yeniden gerçeklenmesini tanımlar.

Referans davranış, G\*Power 3.1.9.7 (Windows) sürümünün `t2-indep` modülünden elde edilen kanıt defterine (`LEDGER.md`) dayanır.

## 2. Matematiksel Model

Verilen parametreler:
- `tails` $\in \{1, 2\}$: Tek yönlü (1) veya iki yönlü (2) hipotez testi.
- `d` ($> 0$): Cohen'in $d$ etki büyüklüğü ($|d|$ kullanılır; $d = 0$ geçersizdir).
- `alpha` ($0 < \alpha < 1$): I. tip hata olasılığı.
- `power` ($0 < 1 - \beta < 1$): Hedef istatistiksel güç (`a-priori` modu).
- `ratio` ($r = n_2 / n_1 > 0$, varsayılan `1.0`): Grup dağılım oranı (`a-priori` modu).
- `n1`, `n2` ($\ge 2$, tamsayı): Grup örneklem büyüklükleri (`post-hoc` modu).

### 2.1. Post Hoc Hesabı (`n1, n2 -> actual_power`)

1. Toplam örneklem: $N = n_1 + n_2$
2. Serbestlik derecesi: $\text{df} = n_1 + n_2 - 2$
3. Merkezsizlik parametresi (noncentrality parameter):
   $$\delta = |d| \sqrt{\frac{n_1 \cdot n_2}{n_1 + n_2}}$$
4. Kritik $t$ değeri:
   - `tails == 1`: $t_{\text{crit}} = F_t^{-1}(1 - \alpha;\; \text{df})$
   - `tails == 2`: $t_{\text{crit}} = F_t^{-1}(1 - \alpha/2;\; \text{df})$
5. Gerçekleşen güç (`actual_power`):
   - `tails == 1`: $1 - F_{\text{nct}}(t_{\text{crit}};\; \text{df}, \delta)$
   - `tails == 2`: $\bigl(1 - F_{\text{nct}}(t_{\text{crit}};\; \text{df}, \delta)\bigr) + F_{\text{nct}}(-t_{\text{crit}};\; \text{df}, \delta)$

> **Not:** İki yönlü testte alt kuyruk terimi $F_{\text{nct}}(-t_{\text{crit}};\; \text{df}, \delta)$ özellikle küçük $d$ ve $\text{power} \approx \alpha$ sınır durumlarında ihmal edilemez; referans uygulamada her zaman dahil edilir (`LEDGER.md#REA-04`).

### 2.2. A Priori Hesabı (`d, alpha, power, ratio -> n1, n2, n_total`)

1. **Sınır koşulu ($\text{power} \le \alpha$):**
   - `tails == 1` veya `tails == 2` için $\text{power} \le \alpha$ olduğunda minimum geçerli örneklem $n_1 = 2, n_2 = \max(2, \text{round}(2r))$ ile hesaplanan güç zaten $\ge \alpha$ olur; ancak `power <= alpha` durumu sınır davranış olarak kontrol edilir ve minimum geçerli grup büyüklüğü ($n_1 \ge 2, n_2 \ge 2$) döndürülür (`LEDGER.md#REA-05`).
2. **Sürekli çözüm ($n_1^*$):**
   - $f(n_1) = \text{power}(n_1,\; r \cdot n_1) - \text{target\_power} = 0$ denklemi üstel braketleme + Brent kök bulma yöntemiyle çözülür ($\varepsilon = 10^{-10}$).
3. **Tamsayıya yuvarlama ve grup oranı dağılımı (`LEDGER.md#REA-02`, `LEDGER.md#REA-03`):**
   - Eşit oranda ($r = 1$): $n_1 = n_2 = \max(2, \lceil n_1^* \rceil)$. Eğer $\text{power}(n_1 - 1, n_1 - 1) \ge \text{target\_power}$ ise $n_1$ bir azaltılır; $\text{power}(n_1, n_1) < \text{target\_power}$ ise $n_1$ bir artırılır.
   - Eşit olmayan oranda ($r \ne 1$):
     - Aday başlangıç: $n_1 = \max(2, \lfloor n_1^* \rfloor)$, $n_2 = \max(2, \text{round}(r \cdot n_1))$.
     - Gerçekleşen güç $\ge \text{target\_power}$ sağlanana kadar $(n_1, n_2)$ çifti $n_2/n_1 \approx r$ oranını koruyarak artırılır: $n_1 \leftarrow n_1 + 1,\; n_2 \leftarrow \max(2, \text{round}(r \cdot n_1))$ (veya $r < 1$ ise simetrik olarak minimum toplam $N$ veren ve $\text{actual\_power} \ge \text{target\_power}$ koşulunu sağlayan en küçük çift seçilir).
4. **Çıktı yuvarlama (`LEDGER.md#REA-06`):**
   - `n1`, `n2`, `n_total`, `df`: tamsayı (`int`).
   - `actual_power`, `critical`, `ncp`: 4 ondalık basamak (`round(x, 4)`).

## 3. CLI Sözleşmesi

Komut adı: `gpower-clone`

### 3.1. A Priori Çağrısı
```bash
gpower-clone --test t2-indep --mode a-priori --tails 2 --d 0.5 --alpha 0.05 --power 0.95 --ratio 1
```
Tek satır JSON çıktısı (çıkış kodu `0`):
```json
{"n1":105,"n2":105,"n_total":210,"actual_power":0.9501,"critical":1.9714,"df":208,"ncp":3.6228}
```

### 3.2. Post Hoc Çağrısı
```bash
gpower-clone --test t2-indep --mode post-hoc --tails 2 --d 0.5 --alpha 0.05 --n1 105 --n2 105
```
Tek satır JSON çıktısı (çıkış kodu `0`):
```json
{"n1":105,"n2":105,"n_total":210,"actual_power":0.9501,"critical":1.9714,"df":208,"ncp":3.6228}
```

### 3.3. Hata Durumu
Geçersiz herhangi bir girdide tek satır JSON ve sıfırdan farklı çıkış kodu (`1` veya `2`):
```json
{"error":"<açıklama>"}
```

## 4. Kabul Kriterleri (Gherkin)

```gherkin
Feature: Bağımsız İki Örneklem t-Testi Güç ve Örneklem Analizi (t2-indep)

  Scenario: Standart a-priori hesabı (iki yönlü, eşit grup, d=0.5, alpha=0.05, power=0.95)
    Given test ailesi "t2-indep" ve mod "a-priori"
    When tails=2, d=0.5, alpha=0.05, power=0.95, ratio=1 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And JSON çıktısında n1=105, n2=105, n_total=210, df=208 olmalıdır
    And actual_power=0.9501, critical=1.9714, ncp=3.6228 olmalıdır

  Scenario: Standart post-hoc hesabı (iki yönlü, n1=105, n2=105, d=0.5, alpha=0.05)
    Given test ailesi "t2-indep" ve mod "post-hoc"
    When tails=2, d=0.5, alpha=0.05, n1=105, n2=105 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And JSON çıktısında actual_power=0.9501, critical=1.9714, df=208, ncp=3.6228 olmalıdır

  Scenario: Tek yönlü (one-tailed) a-priori hesabı
    Given test ailesi "t2-indep" ve mod "a-priori"
    When tails=1, d=0.5, alpha=0.05, power=0.80, ratio=1 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And JSON çıktısında n1=51, n2=51, n_total=102 olmalıdır
    And actual_power >= 0.80 olmalıdır

  Scenario: Eşit olmayan grup oranı (ratio=2)
    Given test ailesi "t2-indep" ve mod "a-priori"
    When tails=2, d=0.5, alpha=0.05, power=0.80, ratio=2 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And n2 / n1 oranı 2.0 değerine en yakın tamsayı çifti olmalıdır
    And actual_power >= 0.80 olmalıdır

  Scenario: Çok küçük etki büyüklüğü (d=0.05)
    Given test ailesi "t2-indep" ve mod "a-priori"
    When tails=2, d=0.05, alpha=0.05, power=0.80, ratio=1 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And n1 >= 6000 ve actual_power >= 0.80 olmalıdır

  Scenario: Çok büyük etki büyüklüğü (d=6.0)
    Given test ailesi "t2-indep" ve mod "a-priori"
    When tails=2, d=6.0, alpha=0.05, power=0.80, ratio=1 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And n1=2, n2=2, n_total=4, df=2 olmalıdır

  Scenario: Hedef güç alpha değerine eşit veya küçük (power <= alpha)
    Given test ailesi "t2-indep" ve mod "a-priori"
    When tails=2, d=0.5, alpha=0.05, power=0.05, ratio=1 parametreleriyle CLI çağrılır
    Then çıkış kodu 0 olmalıdır
    And n1=2, n2=2, n_total=4 olmalıdır

  Scenario: Geçersiz etki büyüklüğü (d <= 0)
    Given test ailesi "t2-indep" ve mod "a-priori"
    When d=0 veya d=-0.5 ile CLI çağrılır
    Then çıkış kodu sıfırdan farklı olmalıdır
    And çıktı geçerli bir JSON olmalı ve "error" anahtarını içermelidir

  Scenario: Geçersiz alpha veya power aralığı
    Given test ailesi "t2-indep" ve mod "a-priori"
    When alpha=1.2 veya alpha=0 veya power=1.0 veya power=0 ile CLI çağrılır
    Then çıkış kodu sıfırdan farklı olmalıdır
    And çıktı geçerli bir JSON olmalı ve "error" anahtarını içermelidir

  Scenario: CLI ve MCP sunucusu çıktı eşliği
    Given aynı girdi parametreleri (t2-indep, a-priori veya post-hoc)
    When hem CLI hem de MCP "calculate_t2_indep" aracı çağrılır
    Then iki katmanın ürettiği JSON sonuçları birebir aynı olmalıdır
```
