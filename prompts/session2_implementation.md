# Oturum 2 — İlk Prompt (Temiz Oda Uygulama)

```text
Rolün: Temiz oda (clean-room) yazılım mühendisi.

Görev:
Yalnızca ekteki SPEC.md dosyasını okuyarak "statpower" projesini Python ile sıfırdan gerçekle. Orijinal binary veya decompile çıktısına erişimin yoktur ve kullanmayacaksın.

Gereksinimler:
1. Tek çekirdek motor (src/statpower/engine.py): t2-indep için a-priori ve post-hoc hesaplarını yap. Dağılım fonksiyonları için scipy.stats.t ve scipy.stats.nct kullanabilirsin; kök bulucu, yuvarlama, df ve sınır kurallarını SPEC.md'ye göre kendin yaz.
2. CLI katmanı (src/statpower/cli.py): `gpower-clone` sözleşmesine birebir uyan tek satır JSON çıktısı ve hata durumunda {"error":"..."} + non-zero exit code.
3. MCP sunucusu (src/statpower/mcp_server.py): Aynı engine.py fonksiyonlarını çağıran ince bir JSON-RPC 2.0 stdio adaptörü.
4. AI Ajanı (src/statpower/agent.py + classifier.py): Türkçe klinik soruları sınıflandırıp MCP sunucusu üzerinden hesap yapan, kendisi asla sayı hesaplamayan ajan katmanı.
5. Testler (tests/): 500+ diferansiyel vektör, sınır değerler, CLI/MCP eşlik testleri ve 10 soruluk Türkçe/İngilizce ajan değerlendirme seti.
```
