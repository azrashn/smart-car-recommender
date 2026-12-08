# AutoMatch — Test Raporu

> **Görev:** T56 · **Issue:** #55 · **Sorumlu:** @azrashn
> **Son otomatik çalıştırma:** 7 Aralık 2026, `main` · Python 3.13, pytest

Bu rapor iki bölümden oluşur: otomatik testlerin sonucu (komutla yeniden üretilebilir) ve elle testlerin sonuç tablosu.
Elle test sütunları, testi yapan kişi tarafından doldurulur. Boş bırakılan satır "yapıldı" anlamına gelmez.

## 1. Otomatik testler

```bash
pytest --cov=app          # tüm testler + kapsam
ruff check .              # stil ve basit hatalar
```

| Sonuç | Değer |
| --- | --- |
| Çalışan test | 714 geçti, 1 atlandı |
| Atlanan test | `tests/test_ai.py::…` (`google-genai` paketi kurulu olmayan ortamda Gemini testi atlanır, beklenen) |
| Toplam kapsam (`app/`) | %98 (1764 satır, 44 satır kapsam dışı) |
| `ruff check .` | Temiz |
| CI | `test` kontrolü her PR'da çalışır, merge için zorunludur |

### 1.1 Modüle göre

| Modül | Test dosyası | Test sayısı | Neyi doğrular |
| --- | --- | --- | --- |
| M1 Veri | `test_vehicle_csv.py`, `test_vehicle_schema.py` | 31 + 28 | CSV şeması, zorunlu alanlar, kaynak bağlantıları, benzersiz ID, Vehicle şeması |
| M2 Tercih | `test_preferences.py`, `test_preferences_api.py`, `test_rule_parser.py`, `test_schemas.py` | 47 + 14 + 200 + 3 | Form doğrulama, normalizasyon, kural tabanlı metin ayrıştırıcı (TR) |
| M3 Motor | `test_engine.py`, `test_scoring.py`, `test_recommendations_api.py` | 7 + 10 + 19 | Sert filtreler, ağırlıklı puan, çelişki raporu, `POST /api/recommendations` |
| M4 AI | `test_ai.py`, `test_ai_engine_integration.py`, `test_ai_extraction.py` | 85 + 7 + 37 | Sağlayıcı soyutlaması, önbellek, güvenlik filtreleri, serbest metinden tercih çıkarma (T31), AI kapalıyken yedek yol |
| M5 Karşılaştırma ve maliyet | `test_compare.py`, `test_cost.py` | 41 + 105 | `GET /api/compare`, yıllık maliyet formülü, uç değerler |
| M6 Senaryo ve akış | `test_scenarios.py`, `test_break_even.py`, `test_e2e_flow.py` | 34 + 30 + 9 | `POST /api/scenarios`, `GET /api/scenarios/break-even`, anket→öneri→karşılaştırma→senaryo akışı |
| Sistem | `test_health.py` | 7 | `/health`, ayarlar, `.env` okuma |

### 1.2 Kapsam notları

- Kapsamı en düşük dosya `app/ai/gemini.py` (%80): gerçek Gemini çağrısı testlerde yapılmaz (ağ ve API anahtarı gerekir). Bu yol elle test edilir (bölüm 2, madde E11–E12).
- `app/engine/scoring.py` ve `app/engine/filters.py` %94: kalan satırlar savunma amaçlı hata dalları.
- Yeni katalog API'si (T05, PR #98), veritabanı (T04, PR #97) ve karşılaştırma sayfası (PR #108) merge olunca rapor güncellenir.

### 1.3 Bilinen sınırlar

- Testler gerçek `data/vehicles.csv` ile çalışır. Akış testleri araç adına değil özelliğe bakar, katalog büyüyünce kırılmaz.
- Eşit puanlı araçların sırası girdi sırasına bağlıdır (kararlı sıralama). Ayrı bir iyileştirme olarak not edildi.
- Ağırlık 0 ("Hiç") motorda henüz desteklenmiyor, arayüzde 1–3 kullanılır.

## 2. Elle testler

Ayrıntılı adımlar: [e2e.md](manual-tests/e2e.md), [scenario.md](manual-tests/scenario.md), [survey.md](manual-tests/survey.md).
Her satır için tarih, tarayıcı ve sonucu (Geçti / Kaldı / Yapılmadı) yazın. Kalanlar için issue açın.

| Kod | Senaryo | Liste | Tarih | Tarayıcı | AI | Sonuç |
| --- | --- | --- | --- | --- | --- | --- |
| E1 | Ana sayfadan ankete geçiş | e2e #1 | | | | Yapılmadı |
| E2 | Anket → ilk 5 araç, gerekçelerle | e2e #2–3 | | | | Yapılmadı |
| E3 | Anketsiz `results.html` yönlendirmesi | e2e #4 | | | | Yapılmadı |
| E4 | Uygun araç yok → çelişki uyarısı | e2e #5 | | | | Yapılmadı |
| E5 | 2 ve 3 araç karşılaştırma | e2e #6 | | | | Yapılmadı |
| E6 | 1 veya 4 araç karşılaştırma uyarısı | e2e #7 | | | | Yapılmadı |
| E7 | Scenario Lab önce/sonra | e2e #8–9, scenario #1–10 | | | | Yapılmadı |
| E8 | Sıra değişimi işaretleri ve başa baş km | scenario #11–17 | | | | Yapılmadı |
| E9 | Anketi değiştirip yeniden çalıştırma | e2e #10 | | | | Yapılmadı |
| E10 | Sayfa yenileme (F5) | e2e #13 | | | | Yapılmadı |
| E11 | AI açık: açıklamalar Türkçe ve doğru | e2e #11 | | | Açık | Yapılmadı |
| E12 | AI anahtarı yok / hata: yedek yol | e2e #12 | | | Hata | Yapılmadı |
| E13 | 375 px genişlikte akış | e2e #14 | | | | Yapılmadı |
| E14 | Anket sayfası ayrıntıları | survey.md | | | | Yapılmadı |

## 3. Bulunan hatalar

Hata bulundukça buraya `#issue` numarasıyla eklenir.

| Issue | Özet | Durum |
| --- | --- | --- |
| — | Henüz elle test turu yapılmadı | — |
