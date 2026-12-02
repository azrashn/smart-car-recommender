# Veri Kaynakları (`data/vehicles.csv`)

> **Modül:** M1 — Araç Verisi ve Katalog · **Sorumlu:** @Belisozcelik · **Görev:** T03
> **Kontrol tarihi (id 2–11):** 2026-11-19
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
| 4 | Opel Astra 1.5 130 HP Dizel AT8 Edition | hatchback / diesel / automatic | 2.350.000 | boş |
| 5 | Renault Megane Sedan Touch 1.3 TCe EDC 140 | sedan / petrol / automatic | 2.199.000 | boş |
| 6 | Renault 5 E-Tech Techno EV52 150 hp | hatchback / electric / automatic | 2.101.000 | boş |
| 7 | Peugeot 2008 Allure 1.2 Hybrid 145 eDCS6 | suv / hybrid / automatic | 2.353.000 | boş (2019 derecesi sona erdi) |
| 8 | Peugeot 3008 Allure 1.2 Hybrid 145 eDCS6 | suv / hybrid / automatic | 2.967.000 | 4 (2025) |
| 9 | Opel Mokka 1.2 136 HP MT6 Edition | suv / petrol / manual | 1.990.000 | boş |
| 10 | Togg T10X V1 RWD Uzun Menzil | suv / electric / automatic | 2.219.668 | 5 (2025) |
| 11 | BYD Seal 390 kW AWD Excellence | sedan / electric / automatic | 4.077.000 | 5 (2023) |
| 21 | Dacia Jogger Extreme TCe 110 7 Koltuk | mpv / petrol / manual | 1.550.000 | 1 (2021) |
| 22 | Skoda Octavia Elite 1.5 TSI mHEV 150 PS DSG | hatchback / hybrid / automatic | 2.780.000 | 5 (2025) |
| 23 | Peugeot Rifter Allure 1.5 BlueHDi 130hp 6MT | mpv / diesel / manual | 1.690.000 | boş (2019 derecesi sona erdi) |
| 24 | Renault Duster evolution Turbo TCe EDC 145 hp | suv / petrol / automatic | 2.050.000 | boş (Renault Duster adıyla test yok) |
| 25 | Honda Jazz e:HEV 1.5L Hibrit Crosstar | hatchback / hybrid / automatic | 2.665.000 | 5 (2020) |
| 26 | Honda HR-V e:HEV 1.5L Hibrit Elegance | suv / hybrid / automatic | 2.820.000 | 4 (2022) |
| 27 | Honda CR-V e:HEV 2.0L Hibrit Advance | suv / hybrid / automatic | 5.530.000 | boş |
| 28 | Peugeot 308 Allure 1.5 BlueHDi 130hp EAT8 | hatchback / diesel / automatic | 2.360.000 | 4 (2022) |
| 29 | Peugeot E-208 GT 100kW | hatchback / electric / automatic | 2.080.000 | boş (2019 derecesi sona erdi) |
| 30 | Peugeot E-2008 Allure 115kW | suv / electric / automatic | 2.245.000 | boş (2019 derecesi sona erdi) |
| 31–35 | Toyota Corolla ×2, Corolla Cross, Renault Clio, Dacia Sandero | — | — | T57 (PR #70) |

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

---

### 26 · Honda HR-V e:HEV 1.5L Hibrit Elegance (T28)

- **Fiyat:** <https://www.honda.com.tr/otomobil/otomobil-fiyat-listesi-2026/honda-hr-v-hibrit-2026-fiyat-listesi> → 2026 model yılı Elegance tavsiye edilen satış fiyatı **2.820.000 TL** (kampanyalı 2.389.000 TL kullanılmadı).
- **Teknik:** <https://www.honda.com.tr/otomobil/modeller/honda-hr-v-hibrit/ozellikler> → 1.5L e:HEV, elektrik motoru **131 PS** (sistem gücü olarak yazıldı), WLTP birleşik **5,4 l/100 km**, bagaj **319 l**, koltuk **5**.
- **Euro NCAP:** 4 yıldız (2022) — <https://www.euroncap.com/en/results/honda/hr-v/47746>

### 27 · Honda CR-V e:HEV 2.0L Hibrit Advance (T28)

- **Fiyat:** <https://www.honda.com.tr/otomobil/otomobil-fiyat-listesi-2026/honda-cr-v-hibrit-2026-fiyat-listesi> → 2026 model yılı Advance tavsiye edilen satış fiyatı **5.530.000 TL**.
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

## Mevcut satırlar (T57 — PR #70 ile eklendi)

| id | Araç | Not |
| --- | --- | --- |
| 31–33 | Toyota Corolla HB, Corolla Sedan, Corolla Cross | 2026-11-18 tarihinde PR #70 ile eklendi |
| 34 | Renault Clio TCe 115 EDC | 2026-11-18 tarihinde PR #70 ile eklendi |
| 35 | Dacia Sandero TCe 100 Expression | 2026-11-18 tarihinde PR #70 ile eklendi |

*(Not: T02 şablonundaki uydurma `id=1 ExampleBrand` satırı T03 kapsamında gerçek araç verileri eklendiği için kaldırıldı.)*

## Değerlendirilip eklenmeyen araçlar

| Araç | Neden |
| --- | --- |
| Fiat Egea Sedan 1.6 Multijet | `fiat.com.tr` dizel WLTP tüketimini yayımlamıyor. |
| VW Polo / Golf / T-Roc | `binekarac.vw.com.tr` fiyat tablosu dinamik yükleniyor. |
| BYD Atto 3 | 19 Kasım 2026 tarihli BYD fiyat listesinde yer almıyor. |
| Hyundai Tucson Hibrit | Hyundai Kasım 2026 fiyat listesinde fiyatı yok. |
| Skoda Octavia Combi | Fiyat listesinde var, ancak `skoda.com.tr` Combi'nin tüketim ve bagaj değerlerini ayrı yayımlamıyor (T38). |
| Opel Astra Sports Tourer, Peugeot 308 SW | 2026 Türkiye fiyat listelerinde yer almıyor (T38). |
| Renault Taliant | Renault binek araç fiyat listesinde yer almıyor (T38). |
| Tesla Model Y | `tesla.com/tr_TR` versiyon fiyatlarını vergiler hariç veriyor; vergiler dahil tutar yalnızca seçili konfigürasyonun tahmini fiyatı (T38). |
| Honda Civic e:HEV | 23.11.2026 tarihli Honda 2026 fiyat listesinde yer almıyor (T38). |
