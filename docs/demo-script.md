# AutoMatch — Demo Senaryosu (3–5 dakika)

> **Görev:** T56 · **Issue:** #55 · **Hazırlayan:** @azrashn
> Demo, `docs/manual-tests/e2e.md` listesindeki akışın kısa halidir. Önce prova edin (T61).

## Hazırlık (demodan önce, 5 dakika)

1. Temiz kurulum: `git pull`, `pip install -r requirements.txt`, `.env` dosyasında `AI_PROVIDER=none` (yedek plan) ya da `gemini` + anahtar.
2. `python -m uvicorn app.main:app` ile başlatın, `http://localhost:8000/health` yanıtını kontrol edin (`ai_provider` doğru mu).
3. Tarayıcıda yeni gizli pencere açın (eski anket verisi kalmasın), yakınlaştırma %100.
4. Yedek: AI açıkken ağ koparsa `AI_PROVIDER=none` ile yeniden başlatın. Kural tabanlı açıklama devreye girer, akış aynı kalır.

## Akış ve süre

| Süre | Ekran | Anlatım | Yapılacak |
| --- | --- | --- | --- |
| 0:00–0:30 | Ana sayfa | Sorun: araç seçerken fiyat, tüketim ve güvenlik arasında kayboluyoruz. AutoMatch, size uyan aracı **neden** uyduğunu göstererek önerir. | Sayfayı göster, "Ankete başla". |
| 0:30–1:15 | Anket | Bütçe, vites, koltuk ve öncelikleri soruyoruz. Hard kısıt ile öncelik ayrı. | Bütçe 3.000.000 TL, otomatik, 5 koltuk, yakıt ekonomisi **yüksek**, güvenlik **yüksek**. Gönder. |
| 1:15–2:15 | Sonuçlar | İlk 5 araç, 0–100 skor. Her araçta güçlü ve zayıf yan, yıllık enerji maliyeti ve açıklama var. Skoru motor hesaplar, açıklamayı AI yazar. AI kapalıyken kural tabanlı açıklama gelir. | 1. aracın gerekçesini aç. "Skor hesaplaması deterministik, AI sıralamayı değiştirmez" de. |
| 2:15–3:00 | Karşılaştırma | İlk 2–3 aracı yan yana: fiyat, tüketim, güvenlik, yıllık maliyet; en iyi değer işaretli. | 3 araç seç, karşılaştır. (Karşılaştırma sayfası merge edildikten sonra; değilse `GET /api/compare?ids=…` çıktısı gösterilir.) |
| 3:00–4:15 | Scenario Lab | "Ya önceliğim değişirse?" Sürgüleri oynatıyoruz, sıralama anında yeniden hesaplanıyor, ▲/▼ ile kim yükseldi görünüyor. | "Performans"ı 3, "Yakıt ekonomisi"ni 1 yap. Özet cümleyi oku. Yıllık km'yi 40.000 yap: maliyet büyür, sıralama değişmez. |
| 4:15–4:45 | Başa baş km (PR #104) | Pahalı hibrit/elektrikli kendini kaç km'de amorti eder? Kazanç yoksa "kapanmaz" der. | İki araç seç, cümleyi oku. |
| 4:45–5:00 | Kapanış | Veriler resmi kaynaklı ve tarihli; eksik veri tahmin edilmez; AI isteğe bağlı. | Katalogdaki kaynak bağlantısını göster (varsa). |

## Çelişki gösterimi (isteğe bağlı, +30 sn)

Anketi bütçe 50.000 TL ile tekrarlayın. Sonuç: boş liste yerine "hangi kısıt engelliyor, neyi gevşetirsen kaç araç açılır" uyarısı.

## Olası sorular

| Soru | Kısa cevap |
| --- | --- |
| AI sıralamayı değiştiriyor mu? | Hayır. Filtre ve skor deterministik motorda. AI yalnızca açıklama ve serbest metin ayrıştırma için. |
| AI kapanırsa? | Kural tabanlı yedek yol çalışır, kullanıcı hata görmez (NFR-02). |
| Veri nereden? | Her araçta resmi üretici sayfası ve fiyat kaynağı, son kontrol tarihiyle (`docs/data-dictionary.md`). |
| Neden bazı araçlarda maliyet yok? | Tüketim verisi yayımlanmamışsa tahmin yapılmaz (NFR-04). |
| Maliyete neler dahil? | Yalnızca enerji (yakıt/elektrik). Sigorta, vergi, bakım, ikinci el değeri dahil değil. |
| Fiyatlar güncel mi? | Örnek fiyattır, kontrol tarihi kartta yazar. |

## Demo günü kontrol listesi

- [ ] `pytest` yeşil, `main` güncel, v1.0.0 etiketi hazır (T61)
- [ ] Çalışan sunucu + yedek terminalde `AI_PROVIDER=none` komutu hazır
- [ ] İnternet yoksa: AI kapalı mod ile prova edilmiş
- [ ] Tarayıcı gizli pencere, ekran paylaşımı testi yapıldı
- [ ] Süre ölçüldü (hedef 4–5 dk), her anlatıcı kendi bölümünü biliyor
