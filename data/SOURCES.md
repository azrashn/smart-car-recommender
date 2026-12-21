# Veri Kaynakları (`data/vehicles.csv`)

> **Modül:** M1 — Araç Verisi ve Katalog · **Sorumlu:** @Belisozcelik · **Görev:** T03
> **Kontrol tarihi (id 2–11):** 2026-11-19
> **Kontrol tarihi (id 36–40, T18):** 2026-11-29
> Kolon tanımları ve birimler: [`docs/data-dictionary.md`](../docs/data-dictionary.md)

## Genel kurallar

- Teknik değerler ve fiyatlar yalnızca **üreticilerin / distribütörlerin resmî Türkiye sayfalarından** alındı. Haber siteleri yalnızca çapraz kontrol için kullanıldı.
- **Fiyatlar örnektir.** `price_try` = tavsiye edilen anahtar teslim **liste** fiyatı (kampanyalı fiyat değil). Fiyatlar her ay değişir; bayi fiyatı farklı olabilir.
- Tüketim ve menzil değerleri **WLTP birleşik (karma)** değerleridir. Kaynak bir aralık verdiyse (ör. 5,2–5,4) **üst değer** yazıldı; böylece maliyet hesabı iyimser olmaz.
- `power_hp`: hibritlerde **birleşik sistem gücü**.
- Kaynakta açıkça yazmayan opsiyonel değerler (`trunk_l`, `euro_ncap_stars`) **boş bırakıldı**, tahmin edilmedi (NFR-04).
- `euro_ncap_stars` yalnızca **geçerliliği süren** Euro NCAP derecelendirmesi için dolduruldu. Süresi dolmuş veya bu kontrolde doğrulanamamış dereceler boş bırakıldı.

## Özet tablo

| id | Araç | Gövde / Yakıt / Vites | Fiyat (TL) | Euro NCAP |
| --- | --- | --- | --- | --- |
| 2 | Hyundai i20 1.0 T-GDI 90 PS 7DCT Jump | hatchback / petrol / automatic | 1.759.000 | 4 (2021) |
| 3 | Opel Corsa 1.2 100 HP MT6 Edition | hatchback / petrol / manual | 1.535.000 | boş |
| 4 | Opel Astra 1.5 130 HP Dizel AT8 Edition | hatchback / diesel / automatic | 2.350.000 | 4 (2022) |
| 5 | Renault Megane Sedan Touch 1.3 TCe EDC 140 | sedan / petrol / automatic | 2.199.000 | boş |
| 6 | Renault 5 E-Tech Techno EV52 150 hp | hatchback / electric / automatic | 2.101.000 | 4 (2024) |
| 7 | Peugeot 2008 Allure 1.2 Hybrid 145 eDCS6 | suv / hybrid / automatic | 2.353.000 | boş (2019 derecesi sona erdi) |
| 8 | Peugeot 3008 Allure 1.2 Hybrid 145 eDCS6 | suv / hybrid / automatic | 2.967.000 | 4 (2025) |
| 9 | Opel Mokka 1.2 136 HP MT6 Edition | suv / petrol / manual | 1.990.000 | 4 (2021) |
| 10 | Togg T10X V1 RWD Uzun Menzil | suv / electric / automatic | 2.219.668 | 5 (2025) |
| 11 | BYD Seal 390 kW AWD Excellence | sedan / electric / automatic | 4.077.000 | 5 (2023) |
| 21 | Dacia Jogger Extreme TCe 110 7 Koltuk | mpv / petrol / manual | 1.550.000 | 1 (2021) |
| 22 | Skoda Octavia Elite 1.5 TSI mHEV 150 PS DSG | hatchback / hybrid / automatic | 2.780.000 | 5 (2025) |
| 23 | Peugeot Rifter Allure 1.5 BlueHDi 130hp 6MT | mpv / diesel / manual | 1.690.000 | boş (2019 derecesi sona erdi) |
| 24 | Renault Duster evolution Turbo TCe EDC 145 hp | suv / petrol / automatic | 2.050.000 | boş (Renault Duster adıyla test yok) |
| 25 | Honda Jazz e:HEV 1.5L Hibrit Crosstar | hatchback / hybrid / automatic | 2.665.000 | 5 (2020) |
| 26 | Honda HR-V e:HEV 1.5L Hibrit Elegance | suv / hybrid / automatic | 2.820.000 | 4 (2022) |
| 27 | Honda CR-V e:HEV 2.0L Hibrit Advance | suv / hybrid / automatic | 6.345.000 | 4 (2024, standart donanım) |
| 28 | Peugeot 308 Allure 1.5 BlueHDi 130hp EAT8 | hatchback / diesel / automatic | 2.360.000 | 4 (2022) |
| 29 | Peugeot E-208 GT 100kW | hatchback / electric / automatic | 2.080.000 | boş (2019 derecesi sona erdi) |
| 30 | Peugeot E-2008 Allure 115kW | suv / electric / automatic | 2.245.000 | boş (2019 derecesi sona erdi) |
| 31–35 | Toyota Corolla ×2, Corolla Cross, Renault Clio, Dacia Sandero | — | — | T57 (PR #70); Euro NCAP: Corolla boş (2019 sona erdi), Corolla Cross 5 (2022), Clio 4 (2025), Sandero 2 (2021) |
| 36 | Skoda Octavia Combi Sportline 1.5 TSI mHEV 150 PS DSG | wagon / hybrid / automatic | 3.560.000 | 5 (2025) |
| 37 | Skoda Superb Combi Laurin & Klement Crystal 2.0 TDI SCR 193 PS DSG 4x4 | wagon / diesel / automatic | 7.360.000 | 5 (2024) |
| 38 | Peugeot 5008 Allure 1.2 Hybrid 145 eDCS6 | suv / hybrid / automatic | 3.426.000 | 4 (2025) |
| 39 | Fiat Egea Sedan Easy 1.6 MultiJet 130 HP MT | sedan / diesel / manual | 1.499.900 | boş |
| 40 | Hyundai Bayon 1.0 T-GDI 90 PS MT Jump | suv / petrol / manual | 1.672.000 | 4 (2021) |
| 41 | Renault Boreal evolution Turbo TCe EDC 145 hp | suv / petrol / automatic | 2.379.000 | boş (Euro NCAP testi yok) |
| 42 | Dacia Logan essential TCe 100 | sedan / petrol / manual | 1.470.000 | 2 (2021) |
| 43 | Citroën ë-C3 Aircross 83 kW Uzun Menzil Collection | suv / electric / automatic | 1.990.000 | boş (yıldızlı derece yok) |
| 44 | Citroën ë-C4 115 kW Max | hatchback / electric / automatic | 2.375.000 | 4 (2021) |
| 45 | Renault Captur techno 1.3 mild hybrid EDC 140 hp | suv / hybrid / automatic | 2.325.000 | 4 (2024) |

---

## Araç bazında kaynaklar

### 2 · Hyundai i20 1.0 T-GDI 90 PS 7DCT Jump

- **Teknik:** Resmî yakıt ekonomisi etiketi (PDF): <https://www.hyundai.com/content/dam/hyundai/tr/tr/images/yakit-emisyon/i20-1-0-T-GDI-7DCT-90-PS.pdf> → WLTP birleşik **6,3 l/100 km**, 142 g/km CO2, 998 cc, 7 ileri DCT.
- **Bagaj:** <https://www.hyundai.com/tr/tr/modeller/i20/tasarim.html> → **352 l**.
- **Güç:** Resmî i20 dijital broşürü → 90 PS (66 kW).
- **Fiyat:** <https://www.hyundai.com/tr/tr/satis/fiyat-listesi.html> (Kasım 2026 listesi). Sayfa fiyat tablosunu dinamik yüklüyor; 1.759.000 TL (Jump DCT, kampanyasız) Kasım 2026 basın listeleriyle çapraz kontrol edildi.
- **Euro NCAP:** 4 yıldız (2021) — <https://www.euroncap.com/en/results/hyundai/i20/46622>

### 3 · Opel Corsa 1.2 100 HP MT6 Edition

- **Teknik:** Opel Türkiye WLTP tablosu: <https://www.opel.com.tr/opel-hakkinda/cevre-yakit-ekonomisi-emisyon-bilgileri.html> → birleşik **5,2–5,4 l/100 km** (üst değer 5,4 yazıldı), 118–126 g/km.
- **Fiyat:** <https://fiyatlisteleri.opel.com.tr/arac/corsa> → MY26 tavsiye edilen anahtar teslim **1.535.000 TL** (kampanyalı 1.460.000 TL, kullanılmadı).
- **Boş alanlar:** `trunk_l` resmî sayfada benzinli sürüm için bulunamadı. Euro NCAP 2019 derecesi (4 yıldız) geçerlilik durumu doğrulanamadığı için boş bırakıldı.

### 4 · Opel Astra 1.5 130 HP Dizel AT8 Edition

- **Teknik:** Aynı Opel WLTP tablosu → birleşik **4,9 l/100 km**, 130 g/km.
- **Fiyat:** <https://fiyatlisteleri.opel.com.tr/tum-araclar> (liste dosyası `Opel_Tum_Modeller_Fiyat_Listesi19.11.2026`) → **2.350.000 TL**.
- **Boş alanlar:** `trunk_l`, `euro_ncap_stars` resmî kaynakta doğrulanamadı.

### 5 · Renault Megane Sedan Touch 1.3 TCe EDC 140

- **Teknik:** <https://www.renault.com.tr/binek-araclar/megane-sedan/teknik-bilgiler.html> → 140 bg, 5 koltuk, bagaj **503 dm³**.
- **Tüketim + fiyat:** <https://www.renault.com.tr/binek-araclar/megane-sedan/konfigurator-yeni.html> → WLTP birleşik **6,2 l/100 km**, başlangıç fiyatı **2.199.000 TL** (Touch).
- **Not:** Model yılı sayfada yazmıyor; güncel satış listesi olduğu için 2026 yazıldı.

### 6 · Renault 5 E-Tech Techno EV52 150 hp

- **Teknik:** <https://www.renault.com.tr/elektrikli-araclar/r5-e-tech-elektrikli/teknik-bilgiler.html> → 110 kW (150 bg), 52 kWh, bagaj **326 dm³**, 5 koltuk.
- **Tüketim / menzil + fiyat:** <https://www.renault.com.tr/elektrikli-araclar/r5-e-tech-elektrikli/konfigurator-yeni.html> → **15,0 kWh/100 km**, WLTP menzil **410 km**, fiyat **2.101.000 TL**.
- **Not:** Konfigüratördeki "aracın fiyatı" (2.101.000 TL) esas alındı. Model yılı sayfada yazmıyor (2026).

### 7 · Peugeot 2008 Allure 1.2 Hybrid 145 eDCS6

- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/2008.html> → birleşik **5,0–5,1 l/100 km** (5,1 yazıldı), 145 hp birleşik güç. 48V hafif hibrit → sözlüğe göre `hybrid`.
- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → 2026 MY **2.353.000 TL**.
- **Boş alanlar:** Sitede bagaj "tavana kadar 545 l" olarak verilmiş; bu VDA standart ölçüsü olmadığı için yazılmadı. Euro NCAP 2019 derecesi (4 yıldız) 1 Ocak 2026'da sona erdi: <https://www.euroncap.com/en/results/peugeot/2008/39840>

### 8 · Peugeot 3008 Allure 1.2 Hybrid 145 eDCS6

- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/3008.html> → birleşik **5,6 l/100 km**, 145 hp birleşik güç (48V hafif hibrit).
- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → 2026 MY **2.967.000 TL**.
- **Euro NCAP:** 4 yıldız (2025) — <https://www.euroncap.com/assessments/peugeot/3008/1141/>. Test edilen sürüm Electric 73 kWh 210; derecenin geçerli olduğu sürümler arasında "Hybrid 145 e-DSC6 - Peugeot 3008" açıkça listeleniyor (5008 / id 38 ile aynı test).
- **Boş alan:** `trunk_l` doğrulanamadı.

### 9 · Opel Mokka 1.2 136 HP MT6 Edition

- **Teknik:** Opel WLTP tablosu → birleşik **5,6 l/100 km**, 127 g/km, manuel.
- **Fiyat:** <https://fiyatlisteleri.opel.com.tr/tum-araclar> → MY26 **1.990.000 TL** (kampanyalı 1.770.000 TL, kullanılmadı).
- **Boş alanlar:** `trunk_l`, `euro_ncap_stars` doğrulanamadı.

### 10 · Togg T10X V1 RWD Uzun Menzil

- **Teknik:** <https://configurator.togg.com.tr/t10x> (V1 RWD Uzun Menzil özeti) → WLTP menzil **523 km**, enerji tüketimi **19,7 kWh/100 km**, 160 kW (**218 PS**).
- **Fiyat:** <https://www.togg.com.tr/en/price-list> → **2.219.668 TL** (opsiyonsuz anahtar teslim). Liste "15/06/2026'dan itibaren geçerli" olarak işaretli. Konfigüratördeki 2.309.668 TL, 19" jant (40.000 TL) ve Tekno-Konfor paketi (50.000 TL) dahil fiyattır.
- **Koltuk:** Resmî sayfa "5 kişilik aile" ifadesini kullanıyor.
- **Euro NCAP:** 5 yıldız (2025). Test edilen sürüm tam olarak bu sürüm (Long Range RWD): <https://www.euroncap.com/en/results/togg/t10x/56128>
- **Boş alan:** `trunk_l` (Togg kaynakları sürüme göre farklı değerler veriyor).

### 11 · BYD Seal 390 kW AWD Excellence

- **Teknik:** Resmî teknik broşür (PDF): <https://www.bydauto.com.tr/storage/pdf/teknik/byd-seal-teknik-ozellikler-ve-donanim-tablosu-23-01-26.pdf> → **18,2 kWh/100 km**, WLTP karma menzil **520 km**, 390 kW (**530 PS**), bagaj **400 l** (+53 l ön bagaj, CSV'ye yazılmadı).
- **Fiyat:** <https://www.bydauto.com.tr/fiyat-listesi> → "19 Kasım 2026 tarihli liste", 2025 model yılı, tavsiye edilen liste **4.077.000 TL** (kampanyalı 3.772.000 TL, kullanılmadı). Bu yüzden `year` = 2025.
- **Euro NCAP:** 5 yıldız (2023) — <https://www.euroncap.com/en/results/byd/seal/50012> (test edilen sürüm Design 4x2; derece model ailesi için yayımlandı).

### 21 · Dacia Jogger Extreme TCe 110 7 Koltuk (T38)

- **Teknik ve fiyat:** Resmî 7 koltuklu konfigüratör: <https://www.dacia.com.tr/modeller/yeni-jogger-7-koltuklu/configurator-v2.html> → "extreme TCe 110 - 7 koltuklu", aracın fiyatı **1.550.000 TL**, benzin, 6 ileri **manuel**, **110 bg**, WLTP birleşik **6,1 l/100 km**, koltuk sayısı **7**. Kontrol: 2026-11-25.
- **Bagaj:** Resmî sayfada yayımlanmıyor → boş bırakıldı.
- **Gövde:** Dacia "5 ila 7 koltuklu aile otomobili" olarak tanıtıyor → sözlüğe göre `mpv`.
- **Euro NCAP:** 1 yıldız (2021) — <https://www.euroncap.com/assessments/dacia/jogger/0947/>. Derece hâlâ geçerli (6 yıl).

### 22 · Skoda Octavia Elite 1.5 TSI mHEV 150 PS DSG (T38)

- **Fiyat:** <https://www.skoda.com.tr/fiyat-listesi> → "5 Kasım 2026 MY 2026 azami fiyat listesi", Elite 1.5 TSI mHEV 150 PS DSG **2.780.000 TL** (kampanyalı 2.385.600 TL, kullanılmadı).
- **Teknik:** <https://www.skoda.com.tr/modeller/octavia/yakit-ekonomisi-ve-co2-emisyonu> → 110 kW (**150 PS**), WLTP birleşik **4,9–5,2 l/100 km** (üst değer 5,2 yazıldı), bagaj **600 / 1.555 dm³** (koltuklar yukarıda 600 yazıldı).
- **Yakıt:** 48V hafif hibrit (mHEV) → sözlüğe göre `hybrid`.
- **Gövde:** Octavia bir liftback; sözlükte karşılığı olmadığı için `hatchback` yazıldı (M1 onayı bekleniyor). Koltuk sayısı sayfada yazmıyor; 5 varsayıldı.
- **Euro NCAP:** 5 yıldız (2025) — <https://www.euroncap.com/assessments/skoda/octavia/1143/> (test edilen sürüm 1.5 TSI; ilk sürümde 2019 derecesi esas alınıp yanlışlıkla boş bırakılmıştı).

### 23 · Peugeot Rifter Allure 1.5 BlueHDi 130hp 6MT (T38)

- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → 2026 MY tavsiye edilen anahtar teslim fiyatı **1.690.000 TL** (30/11/2026'ya kadar geçerli).
- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/rifter.html> → 1.5 BlueHDi 130hp MT, WLTP birleşik **6–6,1 l/100 km** (üst değer 6,1 yazıldı), **130 hp**, bagaj **775 l**.
- **Koltuk:** Sayfa iki sıra koltuk anlatıyor, sayıyı yazmıyor; 5 varsayıldı (M1 onayı bekleniyor).
- **Euro NCAP:** 4 yıldız (2019); derecenin geçerliliği sona erdiği için boş bırakıldı.


### 24 · Renault Duster evolution Turbo TCe EDC 145 hp (T38)

- **Teknik:** <https://www.renault.com.tr/hybrid-araclar/yeni-renault-duster/teknik-bilgiler.html> → turbo TCe EDC 145 hp, 106 kW (**145 bg**), benzin, 7 ileri otomatik (EDC), WLTP birleşik **6,3 l/100 km**, bagaj **594 dm³**, koltuk sayısı **5**.
- **Fiyat:** Resmî konfigüratör <https://www.renault.com.tr/hybrid-araclar/yeni-renault-duster/konfigurator-yeni.html> → "evolution Turbo Tce EDC 145 hp" seçilince aracın fiyatı **2.050.000 TL** (varsayılan Eco-G 120 LPG sürümü kapsam dışı olduğu için kullanılmadı).
- **Euro NCAP:** Model "Dacia Duster" adıyla test edilmiş; Renault Duster için ayrı derece olmadığından tahmin edilmedi, boş bırakıldı.

### 25 · Honda Jazz e:HEV 1.5L Hibrit Crosstar (T38)

- **Fiyat:** <https://www.honda.com.tr/otomobil/otomobil-fiyat-listesi-2026/honda-jazz-hibrit-2026-fiyat-listesi> → 2026 model yılı, 23.11.2026'dan itibaren geçerli, Crosstar tavsiye edilen satış fiyatı **2.665.000 TL** (vergiler dahil).
- **Teknik:** <https://www.honda.com.tr/otomobil/modeller/honda-jazz-hibrit/ozellikler> → 1.5L e:HEV, elektrik motoru **122 PS** (tekerlekleri süren güç; sistem gücü olarak yazıldı), WLTP birleşik **4,8 l/100 km**, bagaj **304 l** (VDA, arka koltuklar dik). Teknik sayfa versiyon ayrımı yapmıyor; koltuk sayısı yazmıyor, 5 varsayıldı.
- **Euro NCAP:** 5 yıldız (2020) — <https://www.euroncap.com/assessments/honda/jazz/0830/>. Derece hâlâ geçerli.

### 26 · Honda HR-V e:HEV 1.5L Hibrit Elegance (T28)

- **Fiyat:** <https://www.honda.com.tr/otomobil/otomobil-fiyat-listesi-2026/honda-hr-v-hibrit-2026-fiyat-listesi> → 2026 model yılı Elegance tavsiye edilen satış fiyatı **2.820.000 TL** (kampanyalı 2.389.000 TL kullanılmadı).
- **Teknik:** <https://www.honda.com.tr/otomobil/modeller/honda-hr-v-hibrit/ozellikler> → 1.5L e:HEV, elektrik motoru **131 PS** (sistem gücü olarak yazıldı), WLTP birleşik **5,4 l/100 km**, bagaj **319 l**, koltuk **5**.
- **Euro NCAP:** 4 yıldız (2022) — <https://www.euroncap.com/en/results/honda/hr-v/47746>

### 27 · Honda CR-V e:HEV 2.0L Hibrit Advance (T28)

- **Fiyat:** <https://www.honda.com.tr/otomobil/otomobil-fiyat-listesi-2026/honda-cr-v-hibrit-2026-fiyat-listesi> → 2026 model yılı Advance tavsiye edilen satış fiyatı **6.345.000 TL** (Aralık 2026 listesi; önceki 5.530.000 TL değeri ZR-V e:HEV'e aitti, 2026-12-07'de düzeltildi).
- **Teknik:** <https://www.honda.com.tr/otomobil/modeller/honda-cr-v-hibrit/ozellikler> → 2.0L e:HEV, elektrik motoru **184 PS** (sistem gücü olarak yazıldı), WLTP birleşik **6,7 l/100 km**, bagaj **579 l**, koltuk **5**.
- **Euro NCAP:** 2024 derecesi donanım paketine göre 4/5 yıldız ayrımı içerdiğinden tahmin edilmedi, boş bırakıldı (NFR-04).

### 28 · Peugeot 308 Allure 1.5 BlueHDi 130hp EAT8 (T28)

- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → 2026 MY Allure tavsiye edilen anahtar teslim fiyatı **2.360.000 TL**.
- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/308.html> → 1.5 BlueHDi **130 hp**, EAT8 otomatik, WLTP birleşik **4,9–5,1 l/100 km** (üst değer 5,1 yazıldı), bagaj **412 l**, koltuk **5**.
- **Euro NCAP:** 4 yıldız (2022) — <https://www.euroncap.com/en/results/peugeot/308/45873>

### 29 · Peugeot E-208 GT 100kW (T28)

- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → 2026 MY GT 100kW tavsiye edilen anahtar teslim fiyatı **2.080.000 TL**.
- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/e-208.html> → 100 kW (**136 hp**), WLTP birleşik menzil **363 km**, tüketim **14,8–15,4 kWh/100 km** (üst değer 15,4 yazıldı), bagaj **309 l**, koltuk **5**.
- **Euro NCAP:** 4 yıldız (2019); derecenin geçerliliği sona erdiği için boş bırakıldı.

### 30 · Peugeot E-2008 Allure 115kW (T28)

- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → 2026 MY Allure 115kW tavsiye edilen anahtar teslim fiyatı **2.245.000 TL**.
- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/2008.html> → 115 kW (**156 hp**), WLTP birleşik menzil **406 km**, tüketim **15,3–15,5 kWh/100 km** (üst değer 15,5 yazıldı), bagaj **434 l**, koltuk **5**.
- **Euro NCAP:** 4 yıldız (2019); derecenin geçerliliği sona erdiği için boş bırakıldı.

### T18 ortak notları (id 36–40, kontrol 2026-11-29)

- **Koltuk sayısı:** Skoda, Fiat ve Hyundai sayfalarında koltuk sayısı rakamla yazmıyor; bu araçlar standart 5 kişilik gövde olarak `seats = 5` girildi. 5008'de resmî sayfa "7 kişilik oturma kapasitesi" diyor.
- **Skoda fiyatları:** "5 Kasım 2026 MY 2026 azami fiyat listesi", "2026 Model Fiyatı" kolonu kullanıldı (kampanyalı fiyat değil).
- **Skoda tüketimi motor bazlı:** Skoda teknik tablosu tüketimi gövdeye göre değil **motora göre** veriyor (sedan ve Combi ayrı değil). Bu yüzden aralığın **üst değeri** yazıldı.
- **Combi bagajı boş:** Skoda teknik tablosundaki bagaj hacmi (Octavia 600 dm³, Superb 645 dm³) sedan/liftback gövdeye ait; Combi için ayrı değer resmî sayfada yok. Sedan değeri Combi'ye **yazılmadı**, `trunk_l` boş bırakıldı.

### 36 · Skoda Octavia Combi Sportline 1.5 TSI mHEV 150 PS DSG

- **Teknik:** <https://www.skoda.com.tr/modeller/octavia/yakit-ekonomisi-ve-co2-emisyonu> → 1.5 TSI mHEV 150 PS DSG: 110 kW (**150 PS**), WLTP birleşik **4,9–5,2 l/100 km** (üst değer **5,2** yazıldı, motor bazlı değer). 48V hafif hibrit (mHEV) → sözlüğe göre `hybrid`.
- **Not (tüketim model geneli):** Skoda'nın teknik tablosu tüketimi gövdeye göre ayırmıyor; 4,9–5,2 l/100 km değeri 1.5 TSI mHEV 150 PS DSG motoru için **model geneli** değerdir (Combi'ye özel ayrı bir değer yok). Bu yüzden aralığın üst değeri (5,2) yazıldı.
- **Fiyat:** <https://www.skoda.com.tr/fiyat-listesi> → "Combi Sportline 1.5 TSI mHEV 150 PS DSG" **3.560.000 TL**.
- **Euro NCAP:** 5 yıldız (2025, yeniden değerlendirme) — <https://www.euroncap.com/assessments/skoda/octavia/1143/>. Derece "5 door 1.5 petrol mild hybrid - 1.5 TSI m-HEV" (Combi) için geçerli. Eski 2019 derecesi sona erdi, kullanılmadı.
- **Boş alan:** `trunk_l` — tablodaki 600 dm³ sedan değeri, Combi'ye yazılmadı.

### 37 · Skoda Superb Combi Laurin & Klement Crystal 2.0 TDI SCR 193 PS DSG 4x4

- **Teknik:** <https://www.skoda.com.tr/modeller/superb/yakit-ekonomisi-ve-co2-emisyonu> → 2.0 TDI 193 PS DSG 4x4: 142 kW (**193 PS**), WLTP birleşik **5,8–5,9 l/100 km** (üst değer **5,9** yazıldı, motor bazlı değer).
- **Fiyat:** <https://www.skoda.com.tr/fiyat-listesi> → "Combi Laurin & Klement Crystal 2,0 TDI SCR 193 PS DSG 4x4" **7.360.000 TL**.
- **Euro NCAP:** 5 yıldız (2024) — <https://www.euroncap.com/assessments/skoda/superb/1022/>. Testler ikiz model VW Passat üzerinde yapıldı, derece Skoda için de geçerli; "5 door 2.0 diesel - 2.0 TDI 4x4" varyantı listede.
- **Boş alan:** `trunk_l` — tablodaki 645 dm³ liftback değeri, Combi'ye yazılmadı.
- **Not:** 4 milyon TL altında resmî TR listelerinde dizel station wagon bulunamadı (Octavia Combi'nin TDI'ı yok; Peugeot listesinde 308 SW, Opel listesinde Astra Sports Tourer, Fiat listesinde Egea wagon yok; Renault ve Citroën listelerinde dizel yok). Bu yüzden Superb Combi TDI seçildi.

### 38 · Peugeot 5008 Allure 1.2 Hybrid 145 eDCS6

- **Teknik:** <https://www.peugeot.com.tr/peugeot-modelleri/5008.html> → WLTP ortalama **5,9 l/100 km**, 133 g/km; bileşik maksimum güç **145 hp** (136 hp içten yanmalı + 21 hp e-motor); "**7 kişilik** oturma kapasitesi". 48V hafif hibrit → `hybrid`.
- **Fiyat:** <https://kampanya.peugeot.com.tr/fiyat-listesi/> → "Yeni 5008 Allure 1.2 Hybrid 145hp eDCS6" 2026 MY tavsiye edilen anahtar teslim **3.426.000 TL** (liste 30/11/2026'ya kadar geçerli).
- **Euro NCAP:** 4 yıldız (2025) — <https://www.euroncap.com/assessments/peugeot/5008/1191/>. Test edilen varyant "Hybrid 145 e-DSC6".
- **Boş alan:** `trunk_l` — sitede yalnızca "3. sıra koltuklar katlandığında yaklaşık 916 l" yazıyor; bu tüm koltuklar açıkken ölçü değil, yazılmadı.

### 39 · Fiat Egea Sedan Easy 1.6 MultiJet 130 HP MT

- **Teknik:** <https://www.fiat.com.tr/modeller/egea/sedan> → Dizel Manuel 1.6: 96 kW (**130 HP**), 6 ileri manuel, bagaj **520 l**.
- **Fiyat:** <https://talep.fiat.com.tr/fiyat-listesi/Binek-Ara%C3%A7-Fiyat-Listesi/Egea-Sedan> → 2026 Model "Easy 1.6 Manuel MultiJet 130 HP GSR", tavsiye edilen anahtar teslim **1.499.900 TL** (nakit kampanyalı 1.449.900 TL, kullanılmadı).
- **Boş alan — tüketim:** Fiat Türkiye dizel Egea için WLTP tüketimi yayımlamıyor. <https://www.fiat.com.tr/modeller/egea/technical-data> yalnızca 1.5 Turbo T4 Hybrid için 5,2 l/100 km veriyor; bu farklı motor, kullanılmadı. `consumption_l_100km` boş: araç yakıt ekonomisi puanı (M3) ve yıllık maliyet (M5) almaz.
- **Boş alan — Euro NCAP:** Egea'nın Avrupa ikizi Fiat Tipo'nun 2016 derecesi var; geçerliliği süren bir derece doğrulanamadı, boş bırakıldı.

### 40 · Hyundai Bayon 1.0 T-GDI 90 PS MT Jump

- **Teknik:** Resmî yakıt ekonomisi etiketi (PDF): <https://dmassets.hyundai.com/is/content/hyundaiautoever/BAYON-1-0-T-GDI-6MT-90-PSpdf> (bağlantı sayfası: <https://www.hyundai.com/tr/tr/satis/brosurler/yakit-ekonomisi-ve-co2-emisyonu.html>) → WLTP birleşik **6,3 l/100 km**, 141 g/km, 998 cc, 6 ileri MT, **90 PS**.
- **Bagaj:** <https://www.hyundai.com/tr/tr/modeller/bayon/donanimlar.html> → "**411 litrelik** bagaj hacmi".
- **Fiyat:** <https://www.hyundai.com/tr/tr/satis/fiyat-listesi.html> → "1.0 T-GDI 90 PS MT Jump (GSR2C & E-Call)" 2026, azami liste fiyatı **1.672.000 TL** (kampanyalı 1.645.000 TL, kullanılmadı).
- **Euro NCAP:** 4 yıldız (2021; 2024 makyaj incelemesiyle sürdürüldü) — <https://www.euroncap.com/assessments/hyundai/bayon/0891/>. "1.0 T-GDI" varyantı listede.

---

### 41 · Renault Boreal evolution Turbo TCe EDC 145 hp (T08)

- **Fiyat:** Renault Aralık 2026 fiyat listesi, evolution Turbo TCe EDC 145 hp → tavsiye edilen anahtar teslim (liste) **2.379.000 TL**. Konfigüratörde (<https://www.renault.com.tr/hybrid-araclar/boreal/konfigurator-yeni.html>) görünen 2.269.000 TL **kampanyalı** fiyat olduğu için kullanılmadı (kontrol 2026-12-07).
- **Teknik:** <https://www.renault.com.tr/hybrid-araclar/boreal/teknik-bilgiler.html> → 106 kW (**145 bg**), 6 ileri EDC çift kavramalı otomatik, koltuk **5**.
- **Tüketim:** konfigüratör WLTP birleşik **6,5**, motorlar sayfası (<https://www.renault.com.tr/hybrid-araclar/boreal/motorlar-guc-aktarma.html>) **6,6 l/100 km** → üst değer **6,6** yazıldı.
- **Boş alanlar:** `trunk_l` — sitede "630 dm3/litre" yazıyor ama VDA ölçüsü olup olmadığı belirtilmiyor (Renault, Logan için aynı alanda litre değerini veriyor). `euro_ncap_stars` — Boreal Euro NCAP'te test edilmedi. Model yılı sayfada yazmıyor; güncel satış konfigüratörü olduğu için 2026 kabul edildi.

### 42 · Dacia Logan essential TCe 100 (T08)

- **Fiyat:** Dacia Aralık 2026 fiyat listesi, essential TCe 100 → liste fiyatı **1.470.000 TL**. Konfigüratörde (<https://www.dacia.com.tr/modeller/yeni-logan/konfigurator-yeni.html>) görünen 1.328.000 TL **kampanyalı** fiyat olduğu için kullanılmadı.
- **Teknik:** <https://www.dacia.com.tr/modeller/yeni-logan/karsilastirma.html> → **100 bg**, 6 ileri manuel, WLTP birleşik **5,5 l/100 km**, koltuk **5**.
- **Bagaj:** <https://www.dacia.com.tr/modeller/yeni-logan/boyutlar.html> → **528 dm³ VDA** / 628 litre. Veri sözlüğü VDA istediği için **528** yazıldı (konfigüratördeki 628 litre değeridir).
- **Euro NCAP:** 2 yıldız (2021). Sandero Stepway'in derecesi Euro NCAP tarafından Logan'a da uygulandı: <https://www.euroncap.com/assessments/dacia/logan/0861pm/>. Katalogdaki Sandero (id 35) ile tutarlı.

### 43 · Citroën ë-C3 Aircross 83 kW Uzun Menzil Collection (T08)

- **Fiyat:** <https://talep.citroen.com.tr/fiyat-listesi/arac/e-c3-aircross> → 2026 MY Collection tavsiye edilen anahtar teslim **1.990.000 TL** (liste 31/12/2026'ya kadar geçerli).
- **Teknik:** <https://talep.citroen.com.tr/dijital-katalog/e-c3-aircross> → 83 kW (**113 hp**), WLTP menzil **399 km**, birleşik **16,1 kWh/100 km**, bagaj **460 l**.
- **Koltuk:** 5. Citroën 7 koltuk seçeneğini yalnızca hibrit C3 Aircross için sunuyor; elektrikli sürüm 5 kişilik.
- **Euro NCAP:** boş. Önceki nesil C3 Aircross'un 2017 derecesi 2024'te sona erdi; yeni nesil için yıldızlı derece yayımlanmadı.

### 44 · Citroën ë-C4 115 kW Max (T08)

- **Fiyat:** <https://talep.citroen.com.tr/fiyat-listesi/arac/e-c4> → 2026 MY Max tavsiye edilen anahtar teslim **2.375.000 TL** (Aralık kampanyalı 2.150.000 TL, kullanılmadı).
- **Teknik:** <https://talep.citroen.com.tr/dijital-katalog/e-c4> → 115 kW (**156 hp**), WLTP ortalama menzil **408 km**, birleşik **15,2 kWh/100 km**, bagaj **380 l**. (Eski katalog PDF'inde 406 km yazıyor; 417 km ise ë-C4 X'in değeri. Güncel resmî dijital katalogdaki tek değer olan 408 km esas alındı, 2026-12-07'de tekrar kontrol edildi.)
- **Euro NCAP:** 4 yıldız (2021). Derece ë-C4 sürümünü de kapsıyor: <https://www.euroncap.com/en/results/citro%C3%ABn/c4/42889>.

### 45 · Renault Captur techno 1.3 mild hybrid EDC 140 hp (T08)

- **Fiyat:** <https://www.renault.com.tr/hybrid-araclar/captur-e-tech/konfigurator-yeni.html> → techno başlangıç fiyatı **2.325.000 TL**.
- **Teknik:** <https://www.renault.com.tr/hybrid-araclar/captur-e-tech/teknik-bilgiler.html> → 104 kW (**140 bg**), 7 ileri çift kavramalı otomatik, WLTP birleşik **5,9 l/100 km**, koltuk **5**. 12V/48V hafif hibrit → sözlüğe göre `hybrid`.
- **Boş alan:** `trunk_l` — 616 l (VDA 536) değeri arka koltuk **en öne kaydırılmış** konum için verilmiş; standart konum yayımlanmadığı için yazılmadı.
- **Euro NCAP:** 4 yıldız (2024, Symbioz ile ortak): <https://www.euroncap.com/assessments/renault/captur/1082/>.

## Mevcut satırlar (T57 — PR #70 ile eklendi)

| id | Araç | Not |
| --- | --- | --- |
| 31–33 | Toyota Corolla HB, Corolla Sedan, Corolla Cross | 2026-11-18 tarihinde PR #70 ile eklendi; Corolla Cross (33) fiyatı 2026-12-07'de Aralık listesine (3.422.000 TL, Flame e-CVT, liste/anahtar teslim) güncellendi |
| 34 | Renault Clio TCe 115 EDC | 2026-11-18 tarihinde PR #70 ile eklendi |
| 35 | Dacia Sandero TCe 100 Expression | 2026-11-18 tarihinde PR #70 ile eklendi. 2026-12-07: fiyat kampanyalı 1.390.000 TL yerine Aralık 2026 liste fiyatı **1.460.000 TL** olarak düzeltildi (veri sözlüğü liste fiyatı ister) |

*(Not: T02 şablonundaki uydurma `id=1 ExampleBrand` satırı T03 kapsamında gerçek araç verileri eklendiği için kaldırıldı.)*

## Değerlendirilip eklenmeyen araçlar

| Araç | Neden |
| --- | --- |
| Fiat Egea Sedan 1.6 Multijet | `fiat.com.tr` dizel WLTP tüketimini yayımlamıyor. |
| VW Polo / T-Roc | `binekarac.vw.com.tr` fiyat tablosu dinamik yükleniyor. |
| BYD Atto 3 | 19 Kasım 2026 tarihli BYD fiyat listesinde yer almıyor. |
| Hyundai Tucson Hibrit | Hyundai Kasım 2026 fiyat listesinde fiyatı yok. |
| Opel Astra Sports Tourer, Peugeot 308 SW | 2026 Türkiye fiyat listelerinde yer almıyor (T38). |
| Renault Taliant | Renault binek araç fiyat listesinde yer almıyor (T38). |
| Tesla Model Y | `tesla.com/tr_TR` versiyon fiyatlarını vergiler hariç veriyor; vergiler dahil tutar yalnızca seçili konfigürasyonun tahmini fiyatı (T38). |
| Honda Civic e:HEV | 23.11.2026 tarihli Honda 2026 fiyat listesinde yer almıyor (T38). |

## T47 (id 46–50, kontrol 2026-12-07)

Teknik ve fiyat kaynak linkleri `data/vehicles.csv` satırlarındadır. Fiyatlar kampanyasız anahtar teslim liste fiyatıdır. Euro NCAP kaynağı: <https://www.euroncap.com>

| id | Araç | Fiyat (TL) | Euro NCAP | Not |
| --- | --- | --- | --- | --- |
| 46 | Volkswagen Golf | 2.390.100 | 5 (2022) | Fiyat listesi tarihi 05/11/2026; bagaj 381 l; koltuk 5 varsayıldı |
| 47 | Ford Puma | 2.261.200 | 4 (2022) | Teknik broşür Ekim 2026; bagaj 456 l (stepneyle 410 l); koltuk 5 varsayıldı; liste fiyatı ford.com.tr -> Fiyat Listesi -> Puma -> Titanium "Opsiyonlar" penceresinden (ana tabloda yalnızca kampanyalı peşin fiyat 2.171.100 görünüyor) |
| 48 | Kia Stonic | 1.960.000 | boş (2017 derecesi sona erdi) | Broşür Eylül 2026; bagaj 352 l (arka koltuklar dik) |
| 49 | Citroën ë-C3 | 1.740.000 | boş | Yeni nesil için sonuç bulunamadı; koltuk 5 varsayıldı |
| 50 | Nissan Juke | 2.351.600 | boş (2019 derecesi sona erdi) | Broşür MY26, Haziran 2026; koltuk 5 varsayıldı |
## T49 · Katalog genişletme (id 51–57, kontrol 2026-12-12)

> **Kaynak istisnası (onaylı):** Resmî TR marka sayfaları WLTP/PS/koltuk/bagaj verisini yayımlamadığı veya erişilemediği için bu gruptaki satırlarda **fiyat** Aralık 2026 marka fiyat listesinin (tavsiye edilen anahtar teslim, kampanyasız) webtekno özetinden, **teknik veri** ise üreticinin kendi dokümanından alındı. Fiyatlar 15–16 Aralık fiyat kontrolünde marka sitesinden tekrar doğrulanmalıdır.

| id | Araç | Gövde / Yakıt / Vites | Fiyat (TL) | Euro NCAP |
| --- | --- | --- | --- | --- |
| 51 | Volkswagen Passat Variant 1.5 eTSI 150 PS DSG Business | wagon / hybrid / automatic | 4.553.100 | boş |
| 52 | Volkswagen Passat Variant 2.0 TDI SCR 193 PS 4MOTION DSG Elegance | wagon / diesel / automatic | 7.623.100 | boş |
| 53 | Volkswagen Passat Variant 2.0 TSI 265 PS 4MOTION DSG R-Line | wagon / petrol / automatic | 7.666.100 | boş |
| 54 | Skoda Superb Sedan Premium 1.5 TSI mHEV 150 PS DSG | sedan / hybrid / automatic | 3.775.900 | 5 (2024) |
| 55 | Skoda Superb Sedan Laurin & Klement Crystal 2.0 TDI 193 PS DSG 4x4 | sedan / diesel / automatic | 7.240.900 | 5 (2024) |
| 56 | Skoda Superb Sedan Laurin & Klement Crystal 2.0 TSI 265 PS DSG 4x4 | sedan / petrol / automatic | 7.340.900 | 5 (2024) |
| 57 | Skoda Superb Combi Prestige 1.5 TSI mHEV 150 PS DSG | wagon / hybrid / automatic | 4.864.900 | 5 (2024) |

### Volkswagen Passat Variant (id 51–53)
- **Fiyat:** <https://www.webtekno.com/volkswagen-aralik-2026-fiyat-listesi-h230086.html> → Aralık 2026 "tavsiye edilen anahtar teslim fiyat" (Business 4.553.100; Elegance 4x4 TDI 7.623.100; R-Line 4x4 TSI 7.666.100).
- **Teknik:** VW teknik veri föyü (PDF): <https://www.vw.sk/dam/files/download/3f16d4757627bc3b5f44fa1610a77b5dd4f1600e/9fd785f4e2e2b65ee47d27a7e1c21362/66181d90-ae9b-4f3d-b8af-5c6886d50ec3/PassatVariant_202501> → WLTP birleşik 1.5 eTSI **5,4–5,6** (üst değer 5,6), 2.0 TDI 4MOTION **5,7–5,8** (5,8), 2.0 TSI 4MOTION **8,1**; güç 150 / 193 / 265 PS; bagaj **690 l**. Koltuk sayısı föyde yok, **5** olarak yazıldı (station wagon, 5 kapı/5 koltuk).
- **Not:** Slovakya VW föyüdür (TR föyü bulunamadı); motor/WLTP değerleri aynı platform için geçerli kabul edildi. 1.5 eTSI 48V hafif hibrit → `hybrid`. Euro NCAP boş bırakıldı.

### Skoda Superb (id 54–57)
- **Fiyat:** <https://webtekno.com/skoda-aralik-2026-fiyat-listesi-h229973.html> → Aralık 2026 tavsiye edilen anahtar teslim (Premium 3.775.900; Combi Prestige 4.864.900; L&K 4x4 TDI 7.240.900; L&K 4x4 TSI 7.340.900). Prestige/Sportline sedan kampanyalı fiyatları kullanılmadı.
- **Teknik:** Škoda Auto doküman: <https://www.skoda-auto.com/_doc/1791927d-65fa-4e9f-9b99-aefe3ec709ac> → 1.5 TSI mHEV tüketim **5,2–5,9** (5,9), 2.0 TDI 4x4 **5,6–6,2** (6,2), 2.0 TSI 4x4 **7,4–8,2** (8,2); güç 110/142/195 kW = 150/193/265 PS; Combi bagaj **690 l**. Değerler dokümanda "WLTP" etiketsiz tek satır olarak veriliyor; üst değer alındı. Sedan bagajı listelenmediği için boş. Koltuk **5**.
- **Euro NCAP:** 5 yıldız (2024), id 37 ile aynı model.

### Katalog genişletme 2 (id 58–66, kontrol 2026-12-12)
Aynı istisna geçerli: fiyat Aralık 2026 marka listesinin webtekno özetinden (tavsiye edilen anahtar teslim, kampanyasız), teknik veri `auto-data.net` model sayfalarından (üretici verisi); tüketimde aralık varsa **üst değer**, menzilde **alt değer** alındı. Euro NCAP hepsinde boş. Fiyatlar 15–16 Aralık kontrolünde marka sitesinden doğrulanmalıdır.

| id | Araç | Gövde / Yakıt | Fiyat (TL) | Not |
| --- | --- | --- | --- | --- |
| 58 | Volvo V60 B4 197 hp Mild Hybrid Plus Dark | wagon / hybrid | 5.937.559 | 6,2–6,9 l/100 km (2022+ DCT/Geartronic sayfası), bagaj 519 l |
| 59 | BMW X1 sDrive20i X-Line | suv / hybrid | 4.903.700 | 5,9–6,6 l/100 km, 170 hp, bagaj 500 l |
| 60 | BMW iX1 eDrive20 X-Line | suv / electric | 4.531.200 | 15,4–17,2 kWh/100 km, menzil 430–475 km, 204 hp, bagaj 490 l |
| 61 | Audi Q4 e-tron SUV (63 kWh, 204 hp) | suv / electric | 4.832.764 | 15,3–18 kWh/100 km, 375–440 km; TR listesinde batarya yazmıyor, 2026 facelift tabanı varsayıldı; bagaj boş |
| 62 | Ford Puma 1.0 EcoBoost Hibrit 125 PS Titanium | suv / hybrid | 2.171.100 | 5,6–6,3 l/100 km (Powershift), bagaj 456 l |
| 63 | Ford Puma 1.0 EcoBoost Hibrit 155 PS ST-Line X | suv / hybrid | 2.536.400 | 5,5–6,3 l/100 km, bagaj 456 l |
| 64 | Ford Kuga 1.5 EcoBoost 186 PS Titanium | suv / petrol | 2.727.200 | 6,8–7,8 l/100 km; bagaj boş |
| 65 | Mercedes-Benz A 200 AMG | hatchback / hybrid | 3.420.500 | 5,8–6,4 l/100 km (facelift 2022+ mild hybrid), bagaj 350 l |
| 66 | Tesla Model Y Performance | suv / electric | 4.966.500 | 16,2 kWh/100 km ve 580 km Tesla EU/TR sayfalarından, 460 hp basın haberinden (CNN Türk); bagaj boş |

### Katalog genişletme 3 · sedan (id 67–69, kontrol 2026-12-12)
Aynı istisna geçerli (fiyat webtekno Aralık 2026 özeti, teknik veri `auto-data.net`; tüketimde üst değer).

| id | Araç | Gövde / Yakıt | Fiyat (TL) | Not |
| --- | --- | --- | --- | --- |
| 67 | Mercedes-Benz C 200 4MATIC AMG Sedan | sedan / hybrid | 6.550.000 | 6,6–7,6 l/100 km, 204 hp, bagaj 455 l |
| 68 | Audi A3 Sedan TFSI 110 kW Advanced | sedan / petrol | 4.297.896 | 5,5–6,0 l/100 km (facelift 35 TFSI), 150 hp, bagaj 425 l; hafif hibrit varyantı olabilir, kötümser değer alındı |
| 69 | Mercedes-Benz E 220 d 4MATIC Exclusive Sedan | sedan / diesel | 11.484.000 | 4,9–5,7 l/100 km, 197 hp, bagaj 540 l |

**Eklenmeyen sedanlar:** BMW 3 Serisi ve 5 Serisi (TR listesindeki 1.597 cc motor, katalogdaki hiçbir güç/versiyonla eşleşmediği için güç doğrulanamadı); Honda Civic (Ocak 2026'da Türkiye satışından kalktı).

### Katalog genişletme 4 · id 70–148 (kontrol 2026-12-12)
Hedef: her gövde tipinde ≥ 30 araç. **İstisna notu (tüm bölüm):** fiyatlar markaların Aralık 2026 fiyat listesinin üçüncü taraf özetlerinden (webtekno; MPV'de araclo.com ve marka sayfaları; Dacia/Volvo için webtekno) alındı — tavsiye edilen anahtar teslim liste fiyatı, kampanyasız. **15–16 Aralık'ta marka sitelerinden yeniden doğrulanacak.** Teknik veri `auto-data.net` model sayfalarından; tüketimde WLTP aralığının **üst değeri**, menzilde **alt değer**, güç PS. Euro NCAP yalnızca mevcut satırlarla aynı modelde ve doğrulanabilir olduğunda dolduruldu, aksi halde boş. Bilinmeyen hücreler boş (NFR-04).

| Gövde | id aralığı | Eklenen | Güncel toplam |
| --- | --- | --- | --- |
| wagon | 70–87 | 18 (Octavia Combi RS, Superb Combi, Passat Variant, C-Serisi All-Terrain, BMW M3 Touring, Audi A5/S5/RS 5 Avant, A6 Avant/allroad/e-tron Avant, V60 2027) | 25 |
| mpv | 88–108 | 21 (Jogger Eco-G, Kangoo Multix, Rifter, Tourneo Courier, Berlingo, SpaceTourer, Traveller, E-Doblo) | 23 |
| sedan | 109–127 | 19 (Egea Sedan, Corolla 1.5/1.8, Superb Sedan, Audi A3/A5/A6 Sedan, E 220 d AMG, Logan Eco-G) | 30 |
| hatchback | 128–142 | 15 (Golf, Yaris, Corolla HB, Clio Alpine, Mégane E-Tech, Corsa hybrid/elektrik, Astra GS) | 30 |
| suv | 143–148 | 6 (Taigo, T-Roc, Tiguan, Kamiq, Kodiaq, Elroq) | 30 |

**Hedefe ulaşılamayanlar:** wagon 25/30 ve mpv 23/30. Nedeni: Aralık 2026 listelerinde olmayan modeller (308 SW, Astra ST, Focus SW, Corolla TS, Egea SW, i30 Wagon, Leon ST, V90, BMW 3/5/Caddy/Multivan/V-Class/Staria/Combo Life/Tourneo Connect-Custom) ya da `auto-data.net`'te eşleşen sayfası olmayan varyantlar (Fiat Doblo ICE, Proace Verso 2.2 180); tahminle satır eklenmedi.

**Bilinen notlar / belirsizlikler**
- Eklenmeyenler: plug-in hibritler (M5 Touring, RS 5 Avant, A6 allroad e-hybrid — tüketim değeri şarj korumalı/belirsiz); Mercedes A 200 AMG Sedan ve CLA 200+ (TR listesinde gövde/batarya belirtilmemiş, eşleşme varsayıma dayanıyordu); Volvo ES90 (auto-data liftback; sedan sayılmadı); BMW 3/5/i4/i5 (motor eşleşmedi); Zafira Life ve Sorento/EV9 (koltuk sayısı belirsiz / SUV); Nissan Townstar Combi (auto-data yalnız Van).
- ~~Dacia Jogger/Logan Eco-G satırları~~ (id 88–91, 126–127): LPG'li oldukları için veri sözlüğündeki MVP kapsamı kuralına göre #157 ile silindi (Azra kararı, 2026-12-20).
- Golf/Corolla/Clio Euro NCAP 5, mevcut aynı model satırlarıyla uyumlu; Yaris ve Mégane E-Tech için doğrulanamadığından boş.
- Bazı Superb/Passat/Corolla satırlarında auto-data tüketimi, aynı modelin önceki satırındaki üretici föyü değerinden farklıdır (ör. Superb mHEV 5,3 vs 5,9). Kaynaklar karışık; marka siteleriyle doğrulama sırasında hizalanmalı.
- Tourneo Courier 2025 model yılı satırları aynı Aralık listesinde ayrıca fiyatlı olduğu için `year=2025` ile eklendi; Volvo V60 "-2027" satırı 2027 model yılı fiyatıdır.

### Katalog genişletme 5 · id 149–218 (kontrol 2026-12-12)
Kullanıcı 30 sınırının aşılabileceğini söyledi; doğrulanabilen varyantlarla devam edildi. Aynı istisna ve konvansiyonlar geçerli (fiyat webtekno/araclo Aralık 2026 özetleri — **15–16 Aralık'ta marka sitelerinden yeniden doğrulanacak**; teknik veri auto-data.net; tüketim üst, menzil alt değer; bilinmeyen hücre boş).

| Gövde | id aralığı | Eklenen |
| --- | --- | --- |
| suv | 149–185 | 37 |
| hatchback | 186–205 | 20 |
| sedan | 206–216 | 11 (C 400 EV, BMW 5 Serisi/i5, Mégane Sedan, Ioniq 6, A6 TDI, S3, RS 3) |
| mpv | 217–218 | 2 (BMW 2 Serisi Active Tourer) |

Güncel toplam (Eco-G silindikten sonra): 202 satır — suv 67, hatchback 50, sedan 39, wagon 25, mpv 21. Satır bazlı belirsizlikler commit geçmişinde ve ilgili spec sayfalarında izlenebilir; eşleşmesi doğrulanamayan varyantlar eklenmedi.

## Euro NCAP geçerlilik kontrolü (tüm katalog, kontrol 2026-12-19)

Kural: Euro NCAP derecesi, derece yılından itibaren **6 yıl** geçerlidir (<https://www.euroncap.com/en/how-to-read-the-stars/>). 2026'da 2019 ve öncesi dereceler geçersizdir. Çift derece verilen modellerde **standart donanım** derecesi yazıldı. Derece model ailesi içindir; aynı modelin bütün satırlarına aynı değer yazıldı. Sonuç: Eco-G satırları silindikten sonra 202 satırdan 139'unda geçerli derece var, 63'ü boş.

**Doldurulan / güncellenen (yıldız, derece yılı):**

| Model | Yıldız | Not ve kaynak |
|---|---|---|
| Opel Astra | 4 (2022) | Astra/308 2022 testi: <https://www.euroncap.com/assessments/opel/astra/0915/> |
| Opel Mokka | 4 (2021) | "ALL Mokkas, including Mokka-e": <https://www.euroncap.com/assessments/opel/mokka/0859/> |
| Renault 5 E-Tech | 4 (2024) | <https://www.euroncap.com/en/results/renault/5/53416> |
| Renault Clio (id 34, 137) | **5 → 4** (2025) | Katalogdaki satırlar Clio VI; Clio VI Aralık 2025'te 4 yıldız aldı (<https://www.euroncap.com/en/results/renault/clio/59039>). 5 yıldız Clio V'nin süresi dolmuş 2019 derecesiydi. |
| Renault Megane E-Tech | 5 (2022) | Renault basın bülteni (2022 protokolü); Euro NCAP sonuç sayfası bağlantısı bulunamadı |
| Renault Kangoo (Multix, binek) | 4 (2021) | Binek Kangoo 2021 testi: <https://www.euroncap.com/press-media/kangoo-and-mokka-return-with-four-stars-in-euro-ncap-safety-tests/>; ticari van ADAS derecesi kullanılmadı |
| Honda CR-V | 4 (2024) | <https://euroncap.com/en/results/honda/cr-v/51119>. Standart donanım 4, Honda SENSING 360 paketiyle 5. TR Advance donanımında paketin standart olduğu doğrulanamadığı için 4. |
| Volkswagen Passat Variant | 5 (2024) | <https://www.euroncap.com/assessments/volkswagen/passat/1021/> (Passat/Superb ikizi) |
| Volkswagen Tiguan | 5 (2024) | "all Tiguans": <https://www.euroncap.com/assessments/vw/tiguan/1033/> |
| Volkswagen Taigo | 5 (2021) | Polo ile yapısal olarak aynı (VW basın bülteni, Mart 2022) |
| Volkswagen T-Roc | 5 (2025) | Katalogdaki satırlar T-Roc II; Aralık 2025 testi: <https://www.euroncap.com/assessments/volkswagen/t-roc/1114/> |
| BMW X1 / iX1 | 5 (2022) | <https://www.euroncap.com/assessments/bmw/x1/0997/> (iX1, X1 derecesinin varyantı) |
| BMW 2 Serisi Active Tourer | 5 (2022) | <https://www.euroncap.com/assessments/bmw/2+series+active+tourer/0996/> |
| BMW 5 Serisi / i5 | 5 (2023) | BMW basın bülteni (2023 testi, i5 dahil); Euro NCAP sonuç sayfası bağlantısı bulunamadı |
| Audi A3 (Sedan/Sportback) | 5 (2025) | Kasım 2025 yeniden değerlendirme, 2026 model yılı VIN'den itibaren geçerli. S3 ve RS 3 varyant listesinde doğrulanamadı → boş. |
| Audi A5 / S5 | 5 (2024) | "all Audi A5s" |
| Audi A6 (C9) | 5 (2024) | Euro NCAP: A6, A5 2024'ün partner modeli |
| Audi A6 e-tron | 5 (2025) | "all A6 e-trons": <https://www.euroncap.com/assessments/audi/a6+e-tron/1105/> |
| Audi Q4 e-tron | 5 (2025) | 2025 yeniden test: <https://euroncap.com/en/results/audi/q4+e-tron/56157> |
| Tesla Model Y | 5 (2025) | <https://www.euroncap.com/assessments/tesla/model+y/1181/> |
| Mercedes-Benz C-Serisi | 5 (2022) | <https://www.euroncap.com/assessments/mercedes-benz/c-class/0920/> |
| Mercedes-Benz E-Serisi | 5 (2023) | <https://www.euroncap.com/assessments/mercedes-benz/e-class/1064/> |
| Ford Puma (id 62, 63) | 4 (2022) | 2022 derecesi, Puma Gen-E de bu dereceyi taşıyor: <https://www.euroncap.com/press-media/euro-ncap-highlights-safety-flaws-in-new-models-as-five-cars-secure-top-ratings/>; id 47 zaten 4'tü |
| Ford Tourneo Courier | 4 (2025) | 2024'te 3 yıldız, arka koltuk güncellemesi sonrası 2025'te 4 (aynı Euro NCAP bülteni) |
| Toyota Yaris | 4 (2025) | <https://www.euroncap.com/en/results/toyota/yaris/57084> (önceki 2020 derecesi 5'ti) |
| Toyota Yaris Cross | 4 (2025) | Kasım 2025 yeniden test (Yaris ile birlikte duyuruldu); 2025 sonuç sayfası bağlantısı bulunamadı |
| Toyota Corolla Cross (id 174, 175) | 5 (2022) | id 33 ile aynı (Euro NCAP 2022 testi) |
| Toyota Corolla (10 satır; 11. satır zaten boştu) | **5 → boş** | Tek derece 2019 (Euro NCAP datasheet: "Rating Expired"). Yeniden test yok. |
| Skoda Octavia (id 195–198) | 5 (2025) | <https://www.euroncap.com/assessments/skoda/octavia/1143/>; id 22/36/70 ile aynı |
| Skoda Kodiaq | 5 (2024) | <https://www.euroncap.com/assessments/skoda/kodiaq/1074/> |
| Skoda Elroq | 5 (2025) | Enyaq ile aynı test: <https://www.euroncap.com/en/results/skoda/enyaq/57984> |
| Skoda Enyaq | 5 (2025) | 2021 derecesi 2025'te yenilendi: <https://www.euroncap.com/en/results/skoda/enyaq/57984> |
| Skoda Fabia | 5 (2021) | Euro NCAP 2021 testi; sonuç sayfası bağlantısı bulunamadı |
| Kia Sportage | 5 (2022) | <https://www.euroncap.com/assessments/kia/sportage/0951/> |
| Seat Leon / Cupra Leon | 5 (2025) | 2020 derecesi 2025'te yeniden değerlendirildi, yine 5: <https://www.euroncap.com/assessments/cupra/leon/1122/>, <https://www.euroncap.com/press-media/euro-ncap-announces-test-results-for-23-new-cars/> |
| Hyundai Ioniq 6 | 5 (2022) | <https://www.euroncap.com/assessments/hyundai/ioniq+6/0952/> |
| Hyundai Bayon (id 176–178) | 4 (2021) | <https://www.euroncap.com/assessments/hyundai/bayon/0891/>; id 40 ile aynı |

**Bilinçli olarak boş bırakılanlar:** Corsa, 2008 / E-2008, E-208, Rifter, Egea Sedan, Stonic, Picanto, Juke, Kuga, V60, Mercedes A-Serisi, BMW M3 (3 Serisi), Skoda Kamiq / Scala / Karoq, Corolla (derece 2019 veya öncesi, süresi dolmuş); Berlingo, SpaceTourer, Traveller, E-Doblo (binek derecesi yok ya da süresi dolmuş; ticari van ADAS dereceleri kullanılmadı); Boreal, Megane Sedan, ë-C3, ë-C3 Aircross, Grande Panda (Euro NCAP yıldız derecesi bulunamadı); Renault Duster (yalnızca Dacia Duster adıyla test edilmiş, önceki karar korundu); Audi S3 / RS 3 (varyant kapsamı doğrulanamadı).

## Bagaj ölçüm kuralı ve tamamlanan değerler (kontrol 2026-12-19)

**Kural (veri sözlüğüne yazıldı):** `trunk_l` = ikinci sıra yerindeyken VDA (dm³) bagaj hacmi. 3. sıralı (6+ koltuklu) araçlarda **3. sıra katlı** değer yazılır; böylece 5 ve 7 koltuklu sürümler aynı yöntemle ölçülür, fazla koltuklar zaten `seats` alanında sayılıyor. Sıvı litre veya "tavana kadar" değerleri kullanılmaz.

| id | Araç | Önce | Sonra | Kaynak |
|---|---|---|---|---|
| 21 | Dacia Jogger 7 koltuk | boş | **565** | Dacia resmî teknik tablo: 7 koltuk, 2. sıra yerinde ve 3. sıra katlı **565 dm³ VDA** / 699 L (<https://www.dacia.ie/range/jogger/dimensions.html>). 160, 3. sıra açıkken olan değerdi; 7 koltuklu Jogger'ın iç hacim puanını sıfıra yakın yapıyordu. |
| 38 | Peugeot 5008 (7 koltuk) | boş | **748** | Stellantis basın bülteni: 5 koltuk düzeninde (3. sıra katlı) **748 litre VDA**; 7 koltuk açıkken 259 L (<https://www.media.stellantis.com/es-es/peugeot/press/nuevo-peugeot-5008-el-espacio-suv-entra-en-una-nueva-dimension>) |
| 8 | Peugeot 3008 | boş | **520** | Stellantis Türkiye basın bülteni: "520 litrelik bagaj hacmi her iki seçenekte de" (<https://www.media.stellantis.com/me-tr/peugeot/press/yeni-peugeot-3008-tuerkiye-de>) |
| 36 | Skoda Octavia Combi | boş | **640** | Skoda: Octavia Combi 640 L (id 70 ile aynı) |
| 37 | Skoda Superb Combi | boş | **690** | Skoda: Superb Combi 690 L, sedan 645 L (id 57/71/72 ile aynı) |
| 54, 55, 56 | Skoda Superb Sedan | boş | **645** | Aynı kaynak (id 118–120 ile aynı) |
| 147 | Skoda Kodiaq (5 koltuk) | boş | **910** | Skoda Storyboard: 5 koltuklu Kodiaq 910 L (id 166–169 ile aynı) |
| 4 | Opel Astra 1.5 Dizel AT8 | boş | **422** | Aynı motor/gövdeli id 142 ile aynı (o satırın teknik kaynağı) |
| 31 | Toyota Corolla 1.8 Hybrid HB | boş | **361** | Aynı motor/gövdeli id 136/199 ile aynı |
| 33 | Toyota Corolla Cross 1.8 Hybrid 140 | boş | **473** | Aynı motor/gövdeli id 174/175 ile aynı |

**Hâlâ boş (16 satır) ve nedeni:** Corsa id 3 (aynı motorlu kardeş satır yok — id 139/140 hibrit; ayrıca `test_missing_data_is_none_not_zero_in_score_breakdown` bu satıra bağlı), 2008, Mokka, Q4 e-tron, Kuga (resmî sayfada VDA değeri bulunamadı, ikincil kaynaklar birbirini tutmuyor); Togg T10X (Togg kaynakları sürüme göre farklı değer veriyor); Boreal ve Captur (ölçüm türü belli değil / koltuk en önde ölçülmüş); Tesla Model Y (Tesla yalnızca ön bagaj ve alt bölme dahil toplam hacim veriyor); Kangoo ×5 (Renault TR broşürü 950 L "litre" veriyor, VDA değil); SpaceTourer, Traveller (9 koltuklu, sabit sıralı, VDA değeri yok).


## Egea Cross (id 219, kontrol 2026-12-21)

### 219 · Fiat Egea Cross Street 1.6 MultiJet 130 HP DCT

- **Teknik:** <https://www.fiat.com.tr/modeller/egea/cross> → Dizel 1.6, 96 kW (**130 HP**), otomatik vites, bagaj **Cross 440 l** (aynı değer <https://www.fiat.com.tr/modeller/egea/technical-data> sayfasında da var).
- **Fiyat:** <https://talep.fiat.com.tr/fiyat-listesi/Binek-Ara%C3%A7-Fiyat-Listesi/Egea-Cross> → 2026 Model "Street 1.6 Otomatik MultiJet 130 HP DCT GSR Traction+", tavsiye edilen anahtar teslim **1.990.900 TL** (nakit kampanyalı 1.890.900 TL, kullanılmadı). Egea Cross listesinde yalnızca otomatik dizel sürümler var; en düşük donanım Street seçildi.
- **Gövde:** Fiat Egea Cross'u crossover olarak tanıtıyor; sözlükteki karşılığı `suv` olduğu için `suv` yazıldı (M1 ile teyit edildi). Koltuk sayısı sayfada yazmıyor; 5 varsayıldı.
- **Tüketim:** `consumption_l_100km` = **4,5** (Egea Sedan id 109 ve 110 ile aynı değer). Fiat Türkiye dizel Egea için WLTP tüketimini kendi sayfasında yayımlamıyor.
- **Boş alan — Euro NCAP:** Egea Cross için geçerli bir Euro NCAP derecesi doğrulanamadı (Avrupa ikizi Fiat Tipo'nun yalnızca 2016 derecesi var, süresi doldu).


## Yeni markalar ve modeller (id 220-234, kontrol 2026-12-22)

Ortak notlar: fiyat = resmî Türkiye sayfasındaki tavsiye edilen anahtar teslim **liste** fiyatı (kampanyalı fiyatlar kullanılmadı); tüketim = WLTP birleşik, aralık varsa üst değer; hibritte güç = sistem gücü; bagaj = arka koltuklar dikken. Koltuk sayısı hiçbir sayfada yazmıyor, 5 varsayıldı. Euro NCAP derecesi euroncap.com'da doğrulanmadığı için tüm satırlarda **boş** (Omoda 5 sayfası "5 yıldız" diyor, bağımsız doğrulanmadı). Hafif hibrit (MHEV) araçlar `hybrid` yazıldı (id 36 ile aynı).

### 220-223 · Opel Frontera
- **Teknik:** <https://data-ipl-live.opelhub.com/?lang=tr-tr&model=frontera> → Hybrid 1.2 145 e-DCT6: sistem gücü **145 HP**, WLTP birleşik **5,3 l/100 km**, bagaj **460 l**. Elektrik 44 kWh: **18,1 kWh/100 km**, menzil **306 km**; 54 kWh: **16,1 kWh/100 km**, **399 km** (tablo değerleri; sayfa başlığında 301/408 km yazıyor, tablo kullanıldı).
- **Fiyat:** <https://fiyatlisteleri.opel.com.tr/arac/yeni-frontera-hybrid> → Edition **2.190.000**, GS **2.290.000** TL. <https://fiyatlisteleri.opel.com.tr/arac/frontera-elektrik> → 44 kWh **1.935.000**, 54 kWh **2.050.000** TL.
- **Boş alan:** Elektrikli sürümlerin motor gücü sayfada yok.

### 224-225 · Opel Grandland
- **Teknik:** <https://data-ipl-live.opelhub.com/?lang=tr-tr&model=grandland> → Hybrid 1.2 145 e-DCT6: **145 HP**, WLTP birleşik **5,4 l/100 km**, bagaj **550 l**.
- **Fiyat:** <https://fiyatlisteleri.opel.com.tr/arac/yeni-grandland> → Edition **2.875.000**, GS **3.050.000** TL. Elektrikli Grandland sürümleri eklenmedi.

### 226-227 · Citroën C5 Aircross
- **Teknik:** <https://talep.citroen.com.tr/dijital-katalog/yeni-c5-aircross-hibrit> → 1.2 Hybrid, kombine **145 HP**, WLTP birleşik **5,5 l/100 km**, bagaj **565 l (VDA)**.
- **Fiyat:** <https://talep.citroen.com.tr/fiyat-listesi/arac/yeni-c5-aircross-hibrit> → Plus **2.865.000**, Max **3.050.000** TL.
- **Marka yazımı:** "Citroën" (id 43, 44 ile aynı); Berlingo ve SpaceTourer satırlarında "Citroen" yazılı, birleştirme M1'e bırakıldı.

### 228-229 · Suzuki Vitara ve S-Cross
- **Teknik:** <https://www.suzuki.com.tr/tr/otomobil/vitara-hibrit.html> → 1.4 Boosterjet 48V mild hybrid **109 PS**, karma **5,7 l/100 km** (4x2), bagaj **362 l** (koltuklar dik). <https://www.suzuki.com.tr/tr/otomobil/s-cross.html> → **109 PS**, karma **5,9 l/100 km** (4x2), bagaj **430 l**.
- **Fiyat:** <https://www.suzuki.com.tr/tr/otomobil/fiyat-listesi.html> → Vitara GL Elegance (tek renk) **2.178.000**, S-Cross GL Elegance **2.365.000** TL (nakit alım fiyatları kullanılmadı). 4x4 ve Black Edition sürümleri eklenmedi.

### 230-232 · Jeep Avenger ve Compass
- **Teknik:** <https://www.jeep.com.tr/yeni-jeep-avenger/e-hybrid/teknik-ozellikler> → Hybrid **110 BG** (sistem), tüketim **4,9–5,0 l/100 km** (üst değer 5,0), bagaj **380 l**. <https://www.jeep.com.tr/jeep-compass/e-hybrid> → **145 HP**, **5,9 l/100 km**, bagaj **550 l**.
- **Fiyat:** <https://arjfiyat.tofas.com.tr/pricelists?brand=jeep> (03.11.2026 tarihli liste) → Yeni Avenger e-Hybrid Summit **2.589.000**, Compass Limited **3.083.000**, Compass Summit **3.460.000** TL. Aynı sayfada eski "Avenger E-Hybrid" satırı 2.359.000 TL; yeni model olan 2.589.000 kullanıldı. Aralık kampanyalı fiyatlar kullanılmadı.

### 233-234 · Omoda 5 ve Jaecoo 7
- **Teknik:** <https://www.omodajaecoo.com.tr/omoda-5/> → **145 HP**, WLTP **7,0 l/100 km**, bagaj **442 l**. <https://www.omodajaecoo.com.tr/jaecoo-7/revive/> → **145 HP**, WLTP **7,0 l/100 km**, bagaj **584 l** (Revive).
- **Fiyat:** <https://www.omodajaecoo.com.tr/fiyat-listesi/> → Omoda 5 Ultima **2.150.000**, Jaecoo 7 Revive 4x2 **2.150.000** TL (31.12.2026'ya kadar geçerli).

### Eklenmeyenler
- **Mini, Porsche, Land Rover, Lexus, Mitsubishi, MG, Mazda:** kullanılabilir resmî liste bulunamadı ya da fiyat aralığı katalogla uyumsuz (ayrıntı PR açıklamasında).

### 235 · Alfa Romeo Tonale
- **Teknik:** <https://www.alfaromeo.com.tr/content/dam/alfa/tr/yakit-ekonomisi-ve-co2-emisyonu/2026/haziran/tonale-ti-emisyon-foyu.pdf> (resmî yakıt ekonomisi föyü, "Tonale Diesel Ti 1.6 130") → WLTP birleşik **5,4 l/100 km**, CO2 142 g/km. Güç **130 HP** (sürüm adından), bagaj <https://www.alfaromeo.com.tr/arac-modelleri/yeni-tonale> sayfasında "500 litreye kadar" → **500 l** (model geneli üst değer; VDA olduğu yazmıyor).
- **Fiyat:** <https://arjfiyat.tofas.com.tr/pricelists?brand=alfa-romeo> (02.09.2026 tarihli liste) → Tonale Diesel 130 Ti DCT **3.725.700 TL**. Liste Aralık ayından eski olabilir.
- **Boş alan:** Euro NCAP doğrulanmadı. Koltuk sayısı 5 varsayıldı.
