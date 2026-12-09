# AutoMatch — Anket Sayfası (T11) Elle Test Kontrol Listesi

> **Sayfa:** `app/static/survey.html`  
> **İlgili Görev:** T11 — Çok adımlı anket sayfası (`survey.html` + `survey.js`)  
> **Modül:** M2 — Tercih Girişi  
> **Sorumlu:** @fatihoguzkaya  
> **Issue:** Refs #5

Bu doküman, anket sayfasının işlevsellik, doğrulama, tarayıcı durumu, API hata yönetimi ve erişilebilirlik gereksinimlerini doğrulamak için elle test adımlarını içerir.

---

## 1. Test Ortamını Başlatma

Backend ve `app/main.py` henüz oluşturulmadığından, statik sayfayı yerel Python HTTP sunucusu ile test edin:

```bash
# Proje kök dizininde veya app/static dizininde:
python -m http.server 8000 --directory app/static
```

Tarayıcıda açın:  
👉 **`http://127.0.0.1:8000/survey.html`**

---

## 2. Adım Adım Doğrulama Senaryoları

### Adım 1: Bütçe Belirleme (`budget_max_try`, `budget_min_try`)

| Test No | Senaryo | Yapılacak İşlem | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **1.1** | Boş Maksimum Bütçe | "Maksimum bütçe" alanını boş bırakıp "İleri" butonuna tıklayın. | İlerleme engellenmeli; alan kırmızı olmalı ve altında `"Maksimum bütçe zorunludur."` hata mesajı çıkmalıdır. | [ ] |
| **1.2** | Negatif / 0 Bütçe | Maksimum bütçeye `-1000` veya `0` girip "İleri"ye tıklayın. | İlerleme engellenmeli; `"Maksimum bütçe 0'dan büyük bir tamsayı olmalıdır."` hatası gösterilmelidir. | [ ] |
| **1.3** | Minimum > Maksimum | Maksimum: `1.000.000`, Minimum: `1.500.000` girip "İleri"ye tıklayın. | `"Minimum bütçe maksimum bütçeden büyük olamaz."` hatası gösterilmelidir. | [ ] |
| **1.4** | Minimum Bütçe 0 | Maksimum: `1.500.000`, Minimum: `0` girip "İleri"ye tıklayın. | Hata vermemeli, Adım 2'ye geçmelidir (şema 0 tabanına izin verir). | [ ] |
| **1.5** | Geçerli Bütçe | Maksimum: `1.500.000`, Minimum: `800.000` (veya boş) girip "İleri"ye tıklayın. | Adım 2'ye geçmeli, ilerleme çubuğu %40 olmalıdır. | [ ] |
| **1.6** | Binlik Ayraç Canlı Biçimlendirme | Maksimum bütçeye `1500000` yazın. | Yazdıkça değer otomatik olarak `1.500.000` (tr-TR nokta ayracı) biçimine dönmelidir. | [ ] |
| **1.7** | Okunabilir Metin Önizlemesi | Maksimum bütçeye `1500000`, minimum bütçeye `850000` yazın. | Maksimum altında `"1,5 milyon TL"`, minimum altında `"850 bin TL"` mavi etiketle görünmelidir. Alan temizlendiğinde önizleme kaybolmalıdır. | [ ] |
| **1.8** | İmleç ve Karakter Filtreleme | `1.500.000` yazdıktan sonra `5` ile `0` arasına tıklayıp rakam ekleyin veya harf tuşlayın. | Harfler yazılmamalı; araya rakam eklenirken imleç sona zıplamamalı, doğru basamakta kalmalıdır. | [ ] |

---

### Adım 2: Kullanım Profili (`usage_type`, `annual_km`)

| Test No | Senaryo | Yapılacak İşlem | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **2.1** | Kullanım Tipi Seçimi | "Şehir içi", "Uzun yol", "Karma" veya "Aile" kartlarına tıklayın. | Seçilen kart mavi vurgulanmalı (`selected`), diğerleri kalkmalıdır. | [ ] |
| **2.2** | Seçim Yapmadan Geçiş | Kullanım tipini seçmeden ve km girmeden "İleri"ye tıklayın. | Her iki alan da opsiyonel olduğundan hata vermeden Adım 3'e geçmelidir. | [ ] |
| **2.3** | Düşük Yıllık km (<1.000) | Yıllık km alanına `500` yazıp "İleri"ye tıklayın. | `"Yıllık km 1.000 ile 200.000 arasında olmalıdır."` hatası gösterilmeli, geçiş engellenmelidir. | [ ] |
| **2.4** | Yüksek Yıllık km (>200.000) | Yıllık km alanına `250000` yazıp "İleri"ye tıklayın. | Aynı şekilde aralık hatası gösterilmelidir. | [ ] |
| **2.5** | Geçerli km | `15000` girip "İleri"ye tıklayın. | Hata vermemeli, Adım 3'e geçmelidir (%60 ilerleme). | [ ] |
| **2.6** | Yıllık km Binlik Ayraç | Yıllık km alanına `25000` yazın. | Yazdıkça otomatik `25.000` olmalıdır. | [ ] |

---

### Adım 3: Araç Tercihleri (`transmission`, `fuel_types`, `body_types`, `min_seats`)

| Test No | Senaryo | Yapılacak İşlem | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **3.1** | Vites Tipi | "Fark etmez", "Manuel" ve "Otomatik" kartlarına tıklayın. | Tekil seçim yapılabilmeli, varsayılan "Fark etmez" (`null`) olmalıdır. | [ ] |
| **3.2** | Yakıt Tipleri (Çoklu) | "Benzin" ve "Hibrit" kartlarını seçin. | Birden fazla kart aynı anda seçili (`selected`) olabilmelidir. | [ ] |
| **3.3** | Kasa Tipleri (Çoklu) | "SUV" seçin, ardından seçim yapmadan bırakmayı deneyin. | Hiçbiri seçilmezse boş liste (`[]`) = "Fark etmez" sayılmalıdır. | [ ] |
| **3.4** | Koltuk Sayısı Sınırları | Koltuk alanına `1` veya `10` girip "İleri"ye tıklayın. | `"Koltuk sayısı 2 ile 9 arasında olmalıdır."` hatası gösterilmelidir. | [ ] |
| **3.5** | Geçerli Koltuk | Koltuk alanına `5` (veya boş) bırakıp "İleri"ye tıklayın. | Adım 4'e geçmelidir (%80 ilerleme). | [ ] |

---

### Adım 4: Öncelikler (`priorities`)

| Test No | Senaryo | Yapılacak İşlem | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **4.1** | Varsayılan Değerler | Adım 4 açıldığında 5 kriterin (Yakıt ekonomisi, İç hacim, Performans, Bütçe uyumu, Güvenlik) butonlarını inceleyin. | Tüm kriterlerde "Orta" butonu mavi aktif (`active`) olmalıdır. | [ ] |
| **4.2** | Değer Değiştirme | Yakıt ekonomisi için "Yüksek", Performans için "Düşük" butonuna tıklayın. | İlgili buton aktifleşmeli, önceki buton pasife dönmelidir. | [ ] |
| **4.3** | İleri Geçiş | "İleri" butonuna tıklayın. | Adım 5 (Özet) ekranına geçmeli, ilerleme çubuğu %100 olmalıdır. | [ ] |

---

### Adım 5: Özet, Düzenleme ve Gönderim

| Test No | Senaryo | Yapılacak İşlem | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **5.1** | Özet Doğruluğu | Özet kartlarındaki değerleri inceleyin. | Önceki adımlarda girilen değerler biçimlendirilmiş olarak (örn: `1.500.000 TL`, `Şehir içi`, `SUV`, `Yüksek (3)`) görünmelidir. | [ ] |
| **5.2** | "Düzenle" ile Adıma Dönüş | "Bütçe" başlığındaki "Düzenle" butonuna tıklayın. | Sayfa Adım 1'e dönmeli, önceki girilen değerler formda korunmalıdır. | [ ] |
| **5.3** | Geri / İleri Butonları | "Geri" butonuna basarak adım adım geri gidin, "İleri" ile özet ekranına dönün. | Veri kaybı olmadan adımlar arasında gezilebilmelidir. | [ ] |

---

## 3. Durum Yönetimi & API Hata Senaryoları

### Senaryo A: Sayfa Yenileme (Draft Persistence)

1. Formda Adım 1 ve Adım 2'yi doldurun (Bütçe: `1.800.000`, Kullanım: `Aile`, km: `20000`).
2. Tarayıcıyı yenileyin (`F5` veya `Ctrl+R`).
3. **Beklenen Sonuç:**
   - Sayfa açıldığında form sıfırlanmamalı; `sessionStorage`'daki taslaktan tüm inputlar ve seçili kartlar geri yüklenmelidir.

---

### Senaryo B: 404 / Ağ Hatası Durumu (Dayanıklılık Testi)

1. Adım 5'te "Önerileri gör" butonuna tıklayın (T12 henüz yazılmadığı için backend 404 veya bağlantı hatası verecektir).
2. **Beklenen Sonuç:**
   - Sayfa ÇÖKMEMELİDİR.
   - Konsolda `AutoMatch: /api/preferences/form unavailable...` uyarısı yazmalıdır.
   - `sessionStorage` kontrol edildiğinde `automatch.preference` anahtarının `Preference` şemasına tam uyumlu JSON ile kaydedildiği görülmelidir:
     ```js
     JSON.parse(sessionStorage.getItem("automatch.preference"))
     ```
   - Ekranda sarı/uyarı kutusu çıkmalı: `"API servisine ulaşılamadı. Tercihleriniz yerel olarak tarayıcınıza kaydedildi."` mesajı ve **"Sonuçlara Devam Et"** butonu görünmelidir.
   - Sayfa otomatik yönlenmemeli, kullanıcı "Sonuçlara Devam Et" butonuna tıklayınca `results.html`'e gitmelidir.

---

### Senaryo C: 422 Unprocessable Entity (Validasyon Yanıtı)

1. API'nin 422 döndürdüğü simüle edildiğinde (`{"detail": [{"loc": ["body", "budget_max_try"], "msg": "Input should be greater than 0"}]}`).
2. **Beklenen Sonuç:**
   - Kırmızı alert kutusu içinde hata ayrıntıları liste (`detail`) formatında kullanıcıya gösterilmelidir.

---

## 4. Mobil Görünüm ve Erişilebilirlik

| Test No | Kriter | Test Adımı | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **4.1** | Responsive Düzen | Geliştirici araçlarında (F12) ekranı 375px genişliğe (iPhone SE) getirin. | Yatay kaydırma çubuğu çıkmamalı, butonlar ve kartlar tek sütunda alt alta düzgün yerleşmelidir. | [ ] |
| **4.2** | Dokunma Alanı (Touch Target) | Mobil görünümde buton ve kart boyutlarını kontrol edin. | Tüm buton ve kartlar en az 44px yüksekliğe sahip olmalıdır. | [ ] |
| **4.3** | Klavye Erişilebilirliği | Yalnızca `Tab`, `Shift+Tab`, `Space` ve `Enter` tuşlarıyla formu doldurun. | Tüm form alanlarına odaklanılabilmeli, kartlar ve butonlar klavyeyle seçilebilmelidir. | [ ] |
| **4.4** | Ekran Okuyucu Desteği | Hata alanlarını inceleyin. | Hata mesajları `aria-live="polite"` konteynerlerinde yer almalı, her `<input>` kendine ait `<label>` ile eşleşmelidir. | [ ] |

---

## 5. Dil Değiştirme Senaryosu (T15)

Menüdeki dil seçici (TR / English) anketin tüm metinlerini, hata mesajlarını, özeti ve önizlemeleri çevirir. Girilen değerler dil değişince kaybolmamalıdır. Sunucu için bölüm 1'deki komut yeterlidir (`/i18n/*.json` aynı sunucudan gelir). Teste başlamadan önce `localStorage`'daki `automatch.lang` anahtarını silin.

| Test No | Senaryo | Yapılacak İşlem | Beklenen Sonuç | Durum |
|---|---|---|---|---|
| **5.1** | Varsayılan dil | Sayfayı ilk kez açın. | Metinler Türkçe, `<html lang="tr">`, seçici "Türkçe" olmalıdır. | [ ] |
| **5.2** | Statik metinler | Seçiciden "English"i seçin. | Başlık, açıklamalar, etiketler, `placeholder`'lar ("e.g. 1,500,000"), düğmeler ve menü İngilizceye dönmeli; `<html lang="en">` olmalıdır. | [ ] |
| **5.3** | Girilen değerler | Maksimum bütçeye `1500000`, minimuma `800000` yazın; dili TR ↔ EN değiştirin. | Değerler silinmemeli, ayraç dile uymalıdır (`1.500.000` ↔ `1,500,000`). Önizleme `"1,5 milyon TL"` ↔ `"1.5 million TL"` olmalıdır. | [ ] |
| **5.4** | Görünen hata | Maksimum bütçeyi boş bırakıp "İleri"ye tıklayın, sonra dili değiştirin. | Hata mesajı yeni dilde yeniden yazılmalı, alan kırmızı kalmalıdır. Aynısını min > max ve yıllık km `500` için de deneyin (`1.000` ↔ `1,000`). | [ ] |
| **5.5** | Adım başlığı | Her adımda dili değiştirin. | "Adım 2 / 5" ↔ "Step 2 / 5" ve adım başlığı değişmeli; adım ve seçili kartlar/öncelikler korunmalıdır. | [ ] |
| **5.6** | Özet | Adım 5'te dili değiştirin. | Özet etiketleri ve değerler (örn. `Aile` ↔ `Family`, `Orta (2)` ↔ `Medium (2)`, `En az 5 koltuk` ↔ `At least 5 seats`, `Belirtilmedi` ↔ `Not specified`) yeni dilde olmalıdır. Kasa tipi "Station wagon" her iki dilde aynı kalır. | [ ] |
| **5.7** | API uyarıları | Senaryo B'deki gibi API'yi kapatıp gönderin; uyarı açıkken dili değiştirin. | Sarı uyarı metni ve "Sonuçlara Devam Et" / "Continue to Results" düğmesi yeni dile geçmelidir. 422 kırmızı uyarısı için de tekrarlayın. | [ ] |
| **5.8** | Gönderilen dil | Dili English yapıp formu gönderin; `JSON.parse(sessionStorage.getItem("automatch.preference")).language` değerine bakın. | Değer `"en"` olmalıdır (TR seçiliyken `"tr"`). | [ ] |
| **5.9** | Kalıcılık | Dili English yapıp sayfayı yenileyin, sonra `results.html`'e geçin. | Dil korunmalı; konsolda hata veya eksik anahtar uyarısı olmamalıdır. | [ ] |
| **5.10** | Mobil (375px) | Dili English yapıp 375px genişlikte adımları gezin. | Daha uzun İngilizce metinlerde yatay kaydırma çıkmamalı, dokunma alanları ≥ 44px kalmalıdır. | [ ] |
