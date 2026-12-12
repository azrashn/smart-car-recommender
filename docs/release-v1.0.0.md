# v1.0.0 Release Hazırlığı

> **Görev:** T61 · **Issue:** #58 · **Hedef:** prova 17 Ara (Per), teslim 18 Ara. 18 Ara tampon gündür, yeni özellik yok.
> Bu belge T61'in **hazırlığıdır**. 6 makinede kurulum, prova ve yayın ekipçe yapılır; sonuçlar aşağıdaki tablolara işlenir.

## 1. Release öncesi kapı (11 Ara feature freeze sonrası)

- [ ] Açık PR kalmadı ya da kalanlar bilinçli olarak v1.1'e bırakıldı
- [ ] `main` üzerinde `pytest` ve `ruff check .` yeşil, CI yeşil
- [ ] `docs/test-report.md` sayıları güncel, elle test tablosu dolu (T56)
- [ ] README'deki kurulum adımları aşağıdaki "Kurulum doğrulaması" ile uyumlu
- [ ] Sürüm numarası `0.1.0` → `1.0.0`: `pyproject.toml` ve `app/__init__.py` (`/health` bunu döndürür)
- [ ] Varsayılan fiyatların tarihi kontrol edildi (`app/cost/defaults.py`, `docs/data-dictionary.md`)
- [ ] `.env` ve API anahtarı repoda yok

## 2. Kurulum doğrulaması (6 makine)

Her üye **temiz bir klasörde** README'deki adımları uygular. Python 3.11+ ve Git dışında bir şey kurulu varsayılmaz.

```bash
git clone https://github.com/azrashn/smart-car-recommender.git
cd smart-car-recommender
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # Windows: copy .env.example .env
python -m app.db.seed                                 # yalnızca T04 (PR #97) merge olduysa
uvicorn app.main:app
```

Kontrol: `http://127.0.0.1:8000/health` → `{"status":"ok",…,"ai_provider":"none"}`, ana sayfa açılıyor, anket → sonuç akışı çalışıyor.

| Üye | İşletim sistemi | Python | Kurulum | AI kapalı demo | AI açık demo | Not |
| --- | --- | --- | --- | --- | --- | --- |
| Azra | | | | | | |
| Sude | | | | | | |
| Belis | | | | | | |
| Fatih | | | | | | |
| Orhan | macOS 26.7 | 3.14.7 | Geçti | Geçti | Geçti | 12.12, temiz klon, Safari; AI açık testi `gemini-3.5-flash-lite` ile (ayrıntı: test-report §2.1) |
| karya-karya | | | | | | |

Sonuç değerleri: **Geçti**, **Kaldı** (issue numarasıyla) ya da boş (yapılmadı).

**1 Aralık ön kontrolü (Azra, Linux, Python 3.13):** `main` temiz bir sanal ortama kuruldu (`pip install -r requirements.txt`), `uvicorn` başladı, `/health` → 200 (`ai_provider: none`), `/` → 200.
Bulgu: README'deki `python -m app.db.seed` adımı `main`'de **çalışmıyor** (`No module named app.db.seed`), çünkü T04 (PR #97) henüz merge değil. PR #97 merge olmadan 6 makine testi yapılmamalı, ya da README adımı o zamana kadar işaretlenmeli.

## 3. Demo provası

[docs/demo-script.md](demo-script.md) akışı baştan sona, iki modda:

1. `AI_PROVIDER=none`: tüm akış hatasız, açıklamalar kural tabanlı.
2. `AI_PROVIDER=gemini` + geçerli anahtar: açıklamalar AI'dan. Anahtarı kaldırınca akış kesilmeden yedek yola düşüyor.

Süre 4–5 dakika. Her bölümü anlatacak kişi önceden belirlenir.

## 4. Yayın adımları

```bash
git checkout main && git pull
git tag -a v1.0.0 -m "AutoMatch v1.0.0"
git push origin v1.0.0
```

Sonra GitHub → Releases → "Draft a new release" → tag `v1.0.0` → aşağıdaki notu yapıştır → Publish. Tag'i yalnızca bu kapıdaki tüm kutular işaretlendikten sonra atın; hatalı tag'i silmek ekip için karışıklık yaratır.

## 5. Release notu taslağı

> Merge edilmeyen özellikleri çıkarın, edilenleri doğrulayın.

```markdown
# AutoMatch v1.0.0

Tercihinize göre araç öneren, **neden** önerdiğini gösteren açıklanabilir öneri sistemi (SENG 461).

## Neler var
- **Anket ve serbest metin:** bütçe, vites, koltuk, yakıt ve öncelikleri girin.
- **Gerekçeli öneriler:** ilk 5 araç, 0–100 skor, güçlü/zayıf yanlar, yıllık enerji maliyeti.
- **Karşılaştırma:** 2–3 aracı yan yana (`GET /api/compare`).
- **Scenario Lab:** yıllık km, yakıt/elektrik fiyatı ve öncelikleri değiştirin; sıralama değişimi (▲/▼) ve iki araç için başa baş km.
- **Çelişki raporu:** uygun araç yoksa hangi kısıtı gevşetmenin kaç araç açacağı söylenir.
- **Şeffaf veri:** her araçta resmi kaynak bağlantısı ve son kontrol tarihi.
- **AI isteğe bağlı:** Gemini ile açıklama ve metin ayrıştırma. Kapalıyken kural tabanlı yedek çalışır.

## Kurulum
README'deki adımlar (Python 3.11+). AI için `.env` içinde `AI_PROVIDER=gemini` ve `GEMINI_API_KEY`.

## Bilinen sınırlar
- Fiyatlar örnek fiyattır, kontrol tarihi kartta yazar.
- Maliyete yalnızca enerji dahildir (sigorta, vergi, bakım, ikinci el değeri yok).
- Tüketim verisi olmayan araçlarda maliyet hesaplanmaz, tahmin yapılmaz.
- Öncelik ağırlığı 0 ("Hiç") desteklenmiyor.
- Arayüz metinleri tam çok dilli değil (Scenario Lab Türkçe, i18n takibi #90).

## Test
Otomatik testler ve kapsam: `docs/test-report.md`.
```
