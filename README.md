# AutoMatch — Smart Car Recommender

**Türkçe** | [English](README.en.md)

> Yapay zekâ destekli, açıklanabilir ve senaryo tabanlı araç öneri ve karar destek web platformu.
> SENG 461 dönem projesi.

![CI](https://github.com/azrashn/smart-car-recommender/actions/workflows/ci.yml/badge.svg)

---

## İçindekiler

1. [Amaç](#amaç)
2. [Kapsam](#kapsam)
3. [Özellikler](#özellikler)
4. [Mimari](#mimari)
5. [Teknolojiler](#teknolojiler)
6. [Kurulum](#kurulum)
7. [Kullanım](#kullanım)
8. [API](#api)
9. [Testler](#testler)
10. [Veri kaynakları](#veri-kaynakları)
11. [Proje yapısı](#proje-yapısı)
12. [Geliştirme süreci](#geliştirme-süreci)
13. [Ekip](#ekip)
14. [Lisans](#lisans)

---

## Amaç

Araç alırken bütçe, yakıt tüketimi, kullanım amacı, iç hacim ve güvenlik gibi pek çok kriteri birlikte değerlendirmek gerekiyor. AutoMatch, kullanıcının ihtiyaçlarını anketle ya da serbest metinle alıyor ve uygun araçları **puanlayıp gerekçesiyle** gösteriyor. Ayrıca kullanıcı yıllık kilometresini veya önceliklerini değiştirdiğinde **sıralamanın nasıl değiştiğini** gösteriyor.

**Problem:** Türkiye'de yeni araç alacak biri fiyat, tüketim, bagaj ve güvenlik bilgisini farklı üretici sitelerinden toplayıp kendisi karşılaştırmak zorunda kalıyor. Tercihleri çeliştiğinde (ör. düşük bütçe + elektrikli SUV) neden hiç sonuç çıkmadığını da göremiyor. AutoMatch bu bilgileri tek, kaynaklı bir katalogda topluyor ve her önerinin nedenini açıkça yazıyor.

**Hedef kullanıcılar:** İlk kez ya da seyrek araç alan, teknik terimlere hâkim olmayan ve kararını gerekçeleriyle görmek isteyen bireysel alıcılar.

## Kapsam

**Kapsamda:**

- 24 markadan 84 modeli kapsayan 202 araç varyantlı, kaynaklı ve tarihli sıfır araç kataloğu
- Anket ve serbest metinle (TR/EN) tercih girişi
- Kural tabanlı filtreleme ve ağırlıklı puanlama (0–100)
- Öneri açıklamaları ve çelişen tercihlerin açıklanması
- 2–3 aracı yan yana karşılaştırma ve yıllık yakıt/enerji maliyeti
- Scenario Lab: km, yakıt fiyatı ve öncelik değişince anlık yeniden sıralama
- Sonuçlarda ilk 5 öneri ve altında tüm uygun araçlar (fiyat ve 100 km maliyetine göre sıralanabilir)
- Araç fotoğrafları: üreticilerin basın sitelerinden alınır, kaynak ve kredi `app/static/img/cars/manifest.json` içindedir; fotoğrafı olmayan araçlar çizimle gösterilir. Fotoğrafların kullanım koşulları her görsel için ayrıca doğrulanmamıştır; proje eğitim amaçlıdır.

**Bilinçli olarak kapsam dışı:** kullanıcı hesapları, canlı ilan toplama, ikinci el fiyat tahmini, bakım/sigorta maliyeti, marka tercihi, LPG/CNG/PHEV araçlar, canlı yayına alma (deploy).

## Özellikler

| Özellik | Açıklama | Ekran görüntüsü |
| --- | --- | --- |
| Araç kataloğu | `catalog.html`: tüm araçları marka, yakıt, kasa, vites ve fiyat aralığına göre filtreleyip sayfalar halinde listeler. Her aracın detayında teknik veri ve fiyat kaynağı bağlantıları ile fiyatın kontrol tarihi görünür; kaynakta olmayan değerler "veri yok" olarak gösterilir. Filtreler adres çubuğunda tutulur (`?fuel_type=electric&id=10`). | <img src="docs/img/catalog.png" alt="Katalog sayfası, elektrikli araç filtresi" width="260"> |
| İhtiyaç analizi | `survey.html` anketi bütçe, kullanım, vites, yakıt, kasa, koltuk ve öncelikleri alır (`POST /api/preferences/form`). Serbest metin `POST /api/preferences/text` ile tercihe çevrilir (kural tabanlı Türkçe/İngilizce ayrıştırıcı, AI açıksa Gemini); yanıtta boş kalan alanlar için en fazla 3 takip sorusu önerilir. Bütün sayfalar TR/EN çalışır (`js/i18n.js`, [docs/i18n.md](docs/i18n.md)). | |
| Öneri motoru | Sert kısıt filtreleme (bütçe, vites, yakıt, koltuk, kasa), 0–100 ağırlıklı puanlama, güçlü/zayıf yan tespiti ve kısıt gevşetme önerileri. `app/engine/filters.py` saf Python fonksiyonları; veritabanı bağımlılığı yoktur. | |
| AI açıklamaları | Gemini yalnızca metinden tercih çıkarır, sonuçları ve çelişkileri açıklar; sıralamayı değiştirmez. Katalogda olmayan sayılar elenir (`app/ai/safeguards.py`), kullanıcı metni prompt'ta sınırlandırılır, yanıtlar önbelleğe alınır (`app/ai/cache.py`). `AI_PROVIDER=none` iken şablon tabanlı yedekler kullanılır. | |
| Karşılaştırma ve maliyet | `results.html` ilk 5 öneriyi skor, güçlü ve zayıf yanlarla gösterir. `compare.html` 2–3 aracı yan yana karşılaştırır (`GET /api/compare`). Yıllık yakıt/enerji maliyeti `app/cost/calculator.py` ile hesaplanır, varsayımlar tek yerde durur (`app/cost/defaults.py`, [docs/cost-model.md](docs/cost-model.md)). | |
| Scenario Lab | `scenario.html`: yıllık km, yakıt/elektrik fiyatı ve öncelikler değişince sıralama yeniden hesaplanır ve her aracın sıra değişimi (▲/▼/=) gösterilir (`POST /api/scenarios`). İki araç için pahalı olanın kaç km'de kendini amorti ettiği hesaplanır (`GET /api/scenarios/break-even`). | |

## Mimari

Tek bir FastAPI uygulaması JSON API'yi ve statik sayfaları sunar. Filtreleme, puanlama ve maliyet hesabı deterministik Python fonksiyonlarıyla yapılır. LLM yalnızca metinden tercih çıkarır ve hesaplanmış sonuçları açıklar; **AI kapalıyken de sistem tam çalışır.**

```
Tarayıcı (HTML/CSS/JS) ──HTTP──▶ FastAPI
                                   ├── catalog   (M1) ──▶ SQLite ◀── data/vehicles.csv
                                   ├── preferences (M2)
                                   ├── engine    (M3)
                                   ├── ai        (M4) ──▶ Gemini API (isteğe bağlı)
                                   ├── cost / compare (M5)
                                   └── scenarios (M6)
```

Ayrıntılar: [docs/architecture.md](docs/architecture.md)

## Teknolojiler

| Katman | Teknoloji |
| --- | --- |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Veritabanı | SQLite, SQLAlchemy 2 |
| Frontend | HTML, CSS, JavaScript, Chart.js |
| AI | Google Gemini API (isteğe bağlı), kural tabanlı yedek |
| Test ve kalite | pytest, pytest-cov, ruff, GitHub Actions |

## Kurulum

**Gereksinimler:** Python 3.11+ ve Git.

```bash
git clone https://github.com/azrashn/smart-car-recommender.git
cd smart-car-recommender

python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env

python -m app.db.seed       # data/vehicles.csv → automatch.db
uvicorn app.main:app --reload
```

Tarayıcıda: <http://127.0.0.1:8000> — API dokümanı: <http://127.0.0.1:8000/docs>

`python -m app.db.seed` başarılı olunca `Seeded 202 vehicles from …/data/vehicles.csv into sqlite:///…/automatch.db` yazar. Kurulum kontrolü: <http://127.0.0.1:8000/health> `{"status":"ok", …, "ai_provider":"none"}` döndürmelidir.

> **Not (`app.db.seed`):** `data/vehicles.csv` dosyasını `app.schemas.vehicle.Vehicle` şemasına göre doğrular (`vehicles` tablosu, `app/db/models.py`). Başlık uyuşmazlığı, tekrarlanan `id`, boş zorunlu kaynak/tarih alanları veya geçersiz enum değerleri varsa hata verir ve veritabanına yazmaz; tekrar çalıştırıldığında idempotent olarak günceller. Uygulama her açılışta da kataloğu CSV'den yeniler; CSV geçersizse eski katalog korunur ve hata loglanır.

**Sık karşılaşılan sorunlar:**

- `python` bulunamadı / sürüm 3.11'den eski: macOS/Linux'ta `python3`, Windows'ta `py -3.11` kullanın.
- `ModuleNotFoundError: No module named 'app'`: komutları proje kök klasöründen (`smart-car-recommender/`) çalıştırın ve sanal ortamın etkin olduğundan emin olun.
- 8000 portu dolu: `uvicorn app.main:app --reload --port 8001`.

### AI'ı açmak (isteğe bağlı)

1. [Google AI Studio](https://aistudio.google.com/)'dan bir API anahtarı alın.
2. `.env` dosyasında şunları ayarlayın:

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=buraya-anahtar
```

`AI_PROVIDER=none` (varsayılan) iken kural ve şablon tabanlı yedekler kullanılır.

## Kullanım

📖 Ayrıntılı kullanım kılavuzu (ekran görüntüleriyle): [docs/user-guide.md](docs/user-guide.md) · [English](docs/user-guide.en.md)

1. **Ana sayfa:** "Ankete başla" ile tercih girin ya da "Kataloğa göz at" ile bütün araçları inceleyin. Sağ üstteki seçiciden dili (Türkçe/English) değiştirebilirsiniz.
2. **Anket:** Bütçenizi, kullanım tipinizi ve önceliklerinizi girin. Formu doldurmak yerine "Serbest metin" sekmesinde aradığınız aracı kendi cümlelerinizle de yazabilirsiniz, örnek metin: *"Şehir içinde kullanacağım, otomatik vites olsun, az yaksın, bütçem 1,5 milyon TL."* Eksik kalan bilgiler size sorulur; onayladıktan sonra sonuçlar sayfasına gidilir. API'yi doğrudan denemek için: `POST /api/preferences/text` (<http://127.0.0.1:8000/docs>).
3. **Sonuçlar:** İlk 5 araç; skor, güçlü ve zayıf yanlar ve açıklamayla listelenir. Hiç araç kalmazsa hangi tercihlerin çeliştiği ve neyin gevşetilebileceği gösterilir.
4. **Karşılaştır:** En fazla 3 aracı seçip yan yana karşılaştırın.
5. **Scenario Lab:** Yıllık km, yakıt fiyatı ve öncelikleri değiştirip sıralamanın nasıl değiştiğini görün.
6. **Katalog:** Araçları filtreleyin; detayda teknik veri ve fiyat kaynakları ile fiyatın kontrol tarihi görünür.

Adım adım demo akışı: [docs/demo-script.md](docs/demo-script.md) · Sayfa akışı: [docs/ui-flow.md](docs/ui-flow.md)

## API

| Method | Endpoint | Açıklama |
| --- | --- | --- |
| GET | `/api/vehicles` | Araç listesi ve filtreler |
| GET | `/api/vehicles/{id}` | Araç detayı |
| POST | `/api/preferences/form` | Anketten tercih |
| POST | `/api/preferences/text` | Serbest metinden tercih |
| POST | `/api/recommendations` | Öneriler veya çelişki raporu |
| GET | `/api/compare?ids=1,2,3` | Karşılaştırma |
| POST | `/api/scenarios` | Senaryo ile yeniden sıralama |
| GET | `/api/scenarios/break-even` | İki araç için amortisman (km ve yıl) |
| GET | `/health` | Uygulama durumu ve AI sağlayıcısı |

Sözleşme: [docs/api-contract.md](docs/api-contract.md)

## Testler

```bash
pip install -r requirements-dev.txt
pytest --cov=app
ruff check .
```

### Uçtan uca testler

`tests/test_e2e_flow.py` anket → öneri → karşılaştırma → senaryo akışını gerçek uygulama ve
gerçek katalogla (AI kapalı) çalıştırır. Araç adı yerine özellikleri doğrular (sıralama,
bütçe ve vites uyumu, adımlar arası tutarlılık), bu yüzden katalog büyüyünce kırılmaz.
Sayfaları gören elle test listesi: [docs/manual-tests/e2e.md](docs/manual-tests/e2e.md).

```bash
pytest tests/test_e2e_flow.py -v
```

### Katalog ve seed testleri

`tests/test_db_seed.py` CSV → SQLite yüklemesini (idempotent; eksik kaynak, geçersiz enum,
tekrarlanan id ve yanlış başlık reddedilir), `tests/test_catalog_api.py` ise
`GET /api/vehicles` ve `GET /api/vehicles/{id}` uç noktalarını test eder: tekli ve çoklu filtre
kombinasyonları (marka büyük/küçük harf duyarsız, fiyat sınırları dahil), sayfalama, 422/404
hataları, detayın CSV satırıyla birebir aynı olması ve açılışta kataloğun CSV'den yenilenmesi.
Beklenen sonuçlar her seferinde CSV'den hesaplandığı için araç eklenince testler kırılmaz;
testler geçici bir veritabanı kullanır, `automatch.db` dosyasına dokunmaz.

```bash
pytest tests/test_db_seed.py tests/test_catalog_api.py -v
```

### Maliyet testleri

Yıllık enerji maliyeti (`app/cost/calculator.py`) şu formülle hesaplanır:
`annual_cost = annual_km / 100 * consumption_per_100km * unit_price`
(yakıtlı ve hibrit araçlar için L/100 km ve TL/L, elektrikliler için kWh/100 km ve TL/kWh).
Testler `tests/test_cost.py` dosyasındadır. Belgedeki örneği (12.000 km, 5,2 L/100 km,
50 TL/L → 31.200 TL) ve gerçek bir katalog satırını (Corolla 1.8 Hybrid Dream) doğrular.
Test edilen uç durumlar:

- 0, 1, 100 ve 10.000.000 km; sıfır fiyat
- eksik ya da yanlış birimdeki tüketim → `None`, tahmin yapılmaz (NFR-04)
- negatif, `nan` ve `inf` girdiler, sıfır tüketim → `ValueError`
- desteklenmeyen ya da büyük harfli `fuel_type` → `ValueError`
- determinizm, km'ye göre doğrusallık, yuvarlama yapılmaması, girdilerin değişmemesi

```bash
pytest tests/test_cost.py -v
pytest --cov=app/cost --cov-report=term-missing --cov-fail-under=70
```

Sonuç özeti ve elle test tablosu: [docs/test-report.md](docs/test-report.md). 3–5 dakikalık demo akışı: [docs/demo-script.md](docs/demo-script.md).

### AI ablation deneyi (T36)

`scripts/ablation.py`, kural tabanlı ayrıştırıcıyı ve Gemini'yi 30 TR/EN cümle üzerinde karşılaştırır (`tests/fixtures/nl_samples.json`). Gerçek Gemini ile ölçülen sonuç (2026-12-19, `gemini-3.5-flash-lite`):

| Sistem | Alan doğruluğu | Geçerli tercih | Ortanca gecikme |
| --- | --- | --- | --- |
| Kural tabanlı | 99/102 (%97,1) | %76,7 | ~0 ms |
| Yalnızca AI | 100/102 (%98,0) | %86,7 | 0,6 sn |
| **AI + kural yedeği** (`/text`'in döndürdüğü) | **102/102 (%100)** | **%86,7** | 0,6 sn |

AI, kuralların kaçırdığı ifadeleri ("2 milyonum var", "like 2 mil") okur; metinde açıkça yazanları (ör. "dizel olmasın") kurallar AI sonucunun üstüne uygular. Bu ölçümde hiçbir istek yedeğe düşmedi; AI cevap vermezse kural tabanlı yedek devreye girer. Anahtarsız çalıştırma: `python scripts/ablation.py --no-ai`. Ayrıntılar: [docs/ablation-results.md](docs/ablation-results.md), [docs/ai-integration.md](docs/ai-integration.md).

## Veri kaynakları

Katalogda 202 araç varyantı var (`data/vehicles.csv`). Teknik bilgiler ve fiyatlar üreticilerin resmî Türkiye sitelerinden alındı; her satırda teknik veri ve fiyat kaynağı bağlantısı ile fiyatın kontrol tarihi (`price_checked_at`) bulunur. Araç bazında kaynaklar ve verilen kararlar: [data/SOURCES.md](data/SOURCES.md)

Veri kuralları ([docs/data-dictionary.md](docs/data-dictionary.md)):

- Tüketim WLTP birleşik değerdir; aralık verilmişse üst değer alınır.
- Fiyat kampanyasız, anahtar teslim **liste fiyatıdır** (TL). Fiyatlar kontrol tarihinden sonra değişebilir.
- Bagaj yalnızca VDA ölçüsüyle yazılır; Euro NCAP yalnızca geçerli bir derece varsa yazılır.
- **NFR-04:** Kaynakta yayımlanmayan değer tahmin edilmez, alan boş bırakılır. Arayüz bunu "veri yok" olarak gösterir, puanlama ve maliyet hesabı bu değeri yok sayar.
- PHEV, LPG ve CNG MVP kapsamı dışındadır.

Yeni araç eklemek için: satırı `data/vehicles.csv` sonuna sıradaki `id` ile ekleyin, kaynaklarını `data/SOURCES.md`'ye yazın ve `pytest tests/test_vehicle_csv.py tests/test_vehicle_schema.py` çalıştırın.


## Proje yapısı

```
app/        uygulama kodu (modül başına bir klasör)
data/       araç verisi (CSV) ve kaynak listesi
docs/       mimari, API, algoritma, test ve kullanım dokümanları
scripts/    yardımcı scriptler (ablation.py: kural tabanlı ve AI karşılaştırması, T36)
tests/      pytest testleri ve fixture'lar
```

## Geliştirme süreci

- Görevler: [GitHub Issues](https://github.com/azrashn/smart-car-recommender/issues) ve [Projects panosu](https://github.com/azrashn/smart-car-recommender/projects)
- Branch ve commit kuralları: [CONTRIBUTING.md](CONTRIBUTING.md)
- Sürümler: [Releases](https://github.com/azrashn/smart-car-recommender/releases)

## Ekip

| Üye | GitHub | Modül | Sorumluluk |
| --- | --- | --- | --- |
| Belis Özçelik | [@Belisozcelik](https://github.com/Belisozcelik) | M1 | Araç verisi ve katalog |
| Fatih Oğuz Kaya | [@fatihoguzkaya](https://github.com/fatihoguzkaya) | M2 | Tercih girişi ve çok dillilik |
| Karya Demirciler | [@karya-karya](https://github.com/karya-karya) | M3 | Öneri motoru |
| Orhan Çardak | [@orhancardak](https://github.com/orhancardak) | M4 | AI katmanı |
| Sude Karakoç | [@SudeKarakoc1](https://github.com/SudeKarakoc1) | M5 | Karşılaştırma, maliyet ve sonuç arayüzü |
| Esma Azra Şahin | [@azrashn](https://github.com/azrashn) | M6 | Scenario Lab, test ve CI |

## Lisans

<!-- Ekip kararı: MIT veya "yalnızca eğitim amaçlı" -->
Bu proje SENG 461 dersi kapsamında eğitim amacıyla geliştirilmiştir.
