# AutoMatch — Test Raporu

> **Görev:** T56 · **Issue:** #55 · **Sorumlu:** @azrashn
> **Son otomatik çalıştırma:** 9 Aralık 2026, `main` · Python 3.13, pytest

Bu rapor iki bölümden oluşur: otomatik testlerin sonucu (komutla yeniden üretilebilir) ve elle testlerin sonuç tablosu.
Elle test sütunları, testi yapan kişi tarafından doldurulur. Boş bırakılan satır "yapıldı" anlamına gelmez.

## 1. Otomatik testler

```bash
pytest --cov=app          # tüm testler + kapsam
ruff check .              # stil ve basit hatalar
```

| Sonuç | Değer |
| --- | --- |
| Çalışan test | 1263 geçti, 0 atlandı (21 Aralık, `main`) |
| Atlanan test | Yok. `google-genai` kurulu olmayan ortamda Gemini testi atlanır (beklenen); `requirements.txt` kurulu ortamda hepsi çalışır |
| Toplam kapsam (`app/`) | %97 (2402 satır, 62 satır kapsam dışı) |
| `ruff check .` | Temiz |
| CI | `test` kontrolü her PR'da çalışır, merge için zorunludur |

### 1.1 Modüle göre

| Modül | Test dosyası | Test sayısı | Neyi doğrular |
| --- | --- | --- | --- |
| M1 Veri ve katalog | `test_vehicle_csv.py`, `test_vehicle_schema.py`, `test_db_seed.py`, `test_catalog_api.py`, `test_catalog_page.py` | 208 + 28 + 10 + 34 + 12 | CSV şeması, zorunlu alanlar, kaynak bağlantıları, benzersiz ID, Vehicle şeması, CSV → SQLite yükleme, `GET /api/vehicles` filtre ve sayfalama, katalog sayfasının TR/EN anahtarları |
| M2 Tercih | `test_preferences.py`, `test_preferences_api.py`, `test_rule_parser.py`, `test_schemas.py`, `test_nl_samples.py`, `test_follow_up.py`, `test_preference_fixes.py` | 47 + 14 + 200 + 3 + 37 + 12 + 137 | Form doğrulama, normalizasyon, kural tabanlı metin ayrıştırıcı (TR), 30 örnek cümlelik doğruluk ölçümü |
| M3 Motor | `test_engine.py`, `test_scoring.py`, `test_recommendations_api.py`, `test_ablation.py` | 7 + 12 + 24 + 4 | Sert filtreler, ağırlıklı puan, çelişki raporu, `POST /api/recommendations` |
| M4 AI | `test_ai.py`, `test_ai_engine_integration.py`, `test_ai_extraction.py`, `test_ai_text_api.py` | 108 + 7 + 68 + 17 | Sağlayıcı soyutlaması, önbellek, güvenlik filtreleri, serbest metinden tercih çıkarma, `POST /api/preferences/text`, AI kapalıyken yedek yol |
| M5 Karşılaştırma ve maliyet | `test_compare.py`, `test_cost.py`, `test_compare_page.py`, `test_compare_i18n.py` | 41 + 105 + 7 + 2 | `GET /api/compare`, yıllık maliyet formülü, uç değerler, karşılaştırma sayfası ve TR/EN anahtarları |
| M6 Senaryo ve akış | `test_scenarios.py`, `test_break_even.py`, `test_e2e_flow.py` | 38 + 30 + 9 | `POST /api/scenarios`, `GET /api/scenarios/break-even`, anket→öneri→karşılaştırma→senaryo akışı |
| Arayüz | `test_i18n.py`, `test_results_ui.py`, `test_ui_a11y.py` | 13 + 4 + 18 | `tr.json` / `en.json` anahtar eşitliği, HTML'deki `data-i18n` anahtarlarının sözlükte olması |
| Sistem | `test_health.py` | 7 | `/health`, ayarlar, `.env` okuma |

### 1.2 Kapsam notları

- Kapsamı en düşük dosyalar: `app/db/session.py` (%82) ve `app/db/seed.py` (%83); `app/ai/gemini.py` %95. Gerçek Gemini çağrısı testlerde yapılmaz (ağ ve API anahtarı gerekir), bu yol elle test edilir (bölüm 2, madde E11–E12). `seed.py` ve `session.py`'de kalan satırlar komut satırı girişi (`main()`) ve bağlantı hata dalları.
- `app/engine/scoring.py` %95 ve `app/engine/filters.py` %94: kalan satırlar savunma amaçlı hata dalları.
- Katalog API'si (T05), veritabanı (T04), katalog sayfası (T06) ve karşılaştırma sayfası (T45) bu çalıştırmaya dahildir. Sayfa testleri HTML/JS dosyalarını ve TR/EN anahtarlarını denetler, tarayıcıda çalıştırılmaz: görsel ve etkileşim kontrolü elle testlerdedir (bölüm 2).

### 1.3 Bilinen sınırlar

- Testler gerçek `data/vehicles.csv` ile çalışır. Akış testleri araç adına değil özelliğe bakar, katalog büyüyünce kırılmaz.
- Eşit puanlı araçların sırası girdi sırasına bağlıdır (kararlı sıralama). Ayrı bir iyileştirme olarak not edildi.
- Ağırlık 0 ("Hiç") motorda henüz desteklenmiyor, arayüzde 1–3 kullanılır.

## 2. Elle testler

Ayrıntılı adımlar: [e2e.md](manual-tests/e2e.md), [scenario.md](manual-tests/scenario.md), [survey.md](manual-tests/survey.md), [ai.md](manual-tests/ai.md).
Her satır için tarih, tarayıcı ve sonucu (Geçti / Kaldı / Yapılmadı) yazın. Kalanlar için issue açın.

| Kod | Senaryo | Liste | Tarih | Tarayıcı | AI | Sonuç |
| --- | --- | --- | --- | --- | --- | --- |
| E1 | Ana sayfadan ankete geçiş | e2e #1 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E2 | Anket → ilk 5 araç, gerekçelerle | e2e #2–3 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E3 | Anketsiz `results.html` yönlendirmesi | e2e #4 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E4 | Uygun araç yok → çelişki uyarısı | e2e #5 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E5 | 2 ve 3 araç karşılaştırma | e2e #6 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E6 | 1 veya 4 araç karşılaştırma uyarısı | e2e #7 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E7 | Scenario Lab önce/sonra | e2e #8–9, scenario #1–10 | 11.12.2026 | Chromium (Playwright) | Kapalı | Kısmen |
| E8 | Sıra değişimi işaretleri ve başa baş km | scenario #11–17 | 11.12.2026 | Chromium (Playwright) | Kapalı | Kısmen |
| E9 | Anketi değiştirip yeniden çalıştırma | e2e #10 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E10 | Sayfa yenileme (F5) | e2e #13 | 11.12.2026 | Chromium (Playwright) | Kapalı | Geçti |
| E11 | AI açık: açıklamalar Türkçe ve doğru | e2e #11, ai.md B1–B9 | | | Açık | Yapılmadı |
| E12 | AI anahtarı yok / hata: yedek yol | e2e #12, ai.md C1–C4 | | | Hata | Yapılmadı |
| E13 | 375 px genişlikte akış | e2e #14 | 11.12.2026 | Chromium (Playwright) | Kapalı | Kısmen |
| E14 | Anket sayfası ayrıntıları | survey.md | | | | Yapılmadı |

Not (11 Aralık, otomatik tarayıcı turu): E1–E10 ve E13 gerçek tarayıcıda (Chromium, Playwright betiği) ve `AI_PROVIDER=none` ile
koşuldu; insan gözüyle bakış yerine geçmez, ama akışın çalıştığını gösterir. `Kısmen` olanlar:
- **E7:** ÖNCE/SONRA açılışı, `=` rozetleri, "Sıralama değişmedi", Sıfırla geçti. "Önce anket yapın" yönlendirmesi, km sürgüsü, ardışık sürükleme ve sunucu durdurma adımları koşulmadı.
- **E8:** Sıra değişim özeti, başa baş km (aynı araç uyarısı ve iki araç sonucu) geçti. Renksiz okunabilirlik, "Kapanmaz" cümlesi ve sürgü etkileri tek tek koşulmadı.
- **E13:** 375 px'te sonuçlar, scenario, katalog ve karşılaştırma sayfalarında yatay taşma yok. Dokunmatik kullanım elle bakılmadı.
- Karşılaştırma sayfasındaki Chart.js grafiği (cdn.jsdelivr.net) test ortamından yüklenemediği için görülmedi; ilk elle turda bir kez bakılmalı.
E11, E12 ve E14 bu turda koşulmadı.

### 2.1 AI elle testi: kişi bazlı sonuçlar (E11, E12)

Her kişi kendi ücretsiz Gemini anahtarıyla [manual-tests/ai.md](manual-tests/ai.md) adımlarını yapar.
Kutuya `Geçti`, `Kaldı (#issue)` ya da `Yapılmadı` yazılır; tarih ve tarayıcı alt satırdadır.

| Adım | Ne denenir | Esma | Fatih | Orhan | Sude | Belis | Karya |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | AI kapalı: referans açıklama | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| A2 | AI kapalı: referans çelişki metni | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B1 | AI açık: Türkçe açıklama | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B2 | AI açık: İngilizce açıklama | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B3 | AI açık: çelişki açıklaması, biçimli sayılar | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B4 | Serbest metin: "bir buçuk milyon", Yöntem: Yapay zekâ | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B5 | Serbest metin: "dizel istemiyorum" | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B6 | Anlamsız metin | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B7 | Prompt injection denemesi | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B8 | 2000 karakter sınırı | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| B9 | Önbellek ve süre (3 tekrar) | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| C1 | Anahtar yok: şablona düşüş | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| C2 | Bozuk anahtar | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| C3 | İnternet kesik | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Yapılmadı |
| C4 | Console'da kırmızı hata yok | Yapılmadı | Yapılmadı | Geçti | Yapılmadı | Yapılmadı | Geçti |
| Tarih / tarayıcı | | | | 12.12 / macOS, Safari | | | 11.12 / Windows |

Not (Orhan, 12 Aralık, temiz klon, macOS 26.7, Python 3.14.7, `gemini-3.5-flash-lite`):
- **A1/B1:** 1.500.000 TL bütçeyle otomatik araç yok (en ucuzu ë-C3, 1.740.000 TL), çelişki ekranı geliyor. Adımlar **2.000.000 TL** ile yapıldı; `manual-tests/ai.md`'deki tutar güncellenmeli.
- **B1:** AI Türkçe metinde puanı "56,7" yerine "56.7" yazdı (sayı doğru, ondalık ayracı İngilizce). Küçük biçim notu.
- **B5:** Dizel seçilmedi ama yakıt "Fark etmez" kaldı. "Fark etmez" dizeli de kapsadığı için sonuçlarda dizel araç çıkabiliyor (örnek: 2,5 milyon, uzun yol → 5. sırada Peugeot Rifter dizel). Doğrusu diğer yakıtları listelemek (benzin, hibrit, elektrik); AI tarafı ayrı PR'da düzeltildi (`extraction-v2`). Kural tabanlı ayrıştırıcı da aynı şekilde `[]` döndürüyor (M2).
- **C1:** Kural tabanlı ayrıştırıcı "bir buçuk milyon"u okuyamadı, bütçe sorusu çıktı (beklenen fark; aynı cümlede AI 1.500.000 TL buldu, B4).

## 3. Bulunan hatalar

Hata bulundukça buraya `#issue` numarasıyla eklenir.

| Issue | Özet | Durum |
| --- | --- | --- |
| #140 | Çelişki ekranında "Engelleyen kısıtlar" ham alan adları gösteriyordu (`budget_max`...); EN öneride "TRY" yazıyordu (Karya'nın AI testi) | Düzeltme PR'ı açık |
