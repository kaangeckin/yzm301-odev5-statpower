# Oturum 1 — İlk Prompt (İnceleme ve Spec Çıkarma)

```text
Rolün: Tersine mühendislik ve davranış analizi uzmanı.

Görev:
G*Power 3.1.9.7 (Windows) uygulamasındaki "t tests -> Means: Difference between two independent means (two groups)" (t2-indep) hesabını REA ve Ghidra araçlarıyla incele.

Kurallar:
1. Yalnızca kanıtlanmış bulguları [REA] etiketiyle kaydet; kılavuz bilgilerini [DOK], kanıtlanmamış çıkarımları [AJAN] olarak ayır.
2. Kılavuzda yazmayan sayısal davranışlara odaklan:
   - a-priori modunda sürekli N'den tamsayı (n1, n2) yuvarlama kuralı
   - Eşit olmayan grup oranında (ratio = N2/N1 != 1) n1 ve n2 dağıtımı
   - İki yönlü testte alt kuyruk terimi (F_nct(-t_crit))
   - Çok küçük d, çok büyük d ve power <= alpha sınır değerleri
   - Geçersiz girdilerde doğrulama sırası ve hata mesajları
3. Hiçbir uygulama kodu yazma ve decompile çıktısını kaynak koda aktarma.
4. Çıktı olarak yalnızca SPEC.md (Gherkin kabul kriterli) ve LEDGER.md (kanıt defteri) üret.
```
