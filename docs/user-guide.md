# AutoMatch Kullanım Kılavuzu

**Türkçe** | [English](user-guide.en.md)

AutoMatch, bütçenize ve önceliklerinize göre araçları puanlar ve **neden önerdiğini** gösterir. Bu kılavuz uygulamayı hiç kullanmamış biri için yazıldı; teknik bilgi gerekmez.

## İçindekiler

1. [Uygulamayı başlatma](#1-uygulamayı-başlatma)
2. [Ana sayfa](#2-ana-sayfa)
3. [Anket](#3-anket)
4. [Sonuçlar](#4-sonuçlar)
5. [Katalog](#5-katalog)
6. [Karşılaştırma](#6-karşılaştırma)
7. [Scenario Lab](#7-scenario-lab)
8. [Dil değiştirme (TR/EN)](#8-dil-değiştirme-tren)
9. [Sık karşılaşılan durumlar](#9-sık-karşılaşılan-durumlar)
10. [Gizlilik](#10-gizlilik)

---

## 1. Uygulamayı başlatma

Kurulum adımları [README.md](../README.md#kurulum) içinde anlatılıyor; burada tekrar etmiyoruz. Kısaca: bağımlılıkları kurun, veriyi yükleyin (`python -m app.db.seed`), sunucuyu başlatın (`uvicorn app.main:app`) ve tarayıcıda <http://127.0.0.1:8000> adresini açın.

Üst menü her sayfada aynıdır: **Ana sayfa · Anket · Sonuçlar · Katalog · Karşılaştır · Scenario Lab** ve sağda dil seçici.

## 2. Ana sayfa

**Ne işe yarar?** Uygulamayı tanıtır ve iki yoldan birine yönlendirir.

![Ana sayfa](img/user-guide/01-home.png)

1. **Ankete başla**: ihtiyaçlarınızı soran 5 adımlı ankete gider (önerilen yol).
2. **Kataloğa göz at**: anket yapmadan tüm araçları gezmenizi sağlar.

Altındaki üç kutu uygulamanın temel fikrini özetler: gerekçeli öneriler, Scenario Lab ve şeffaf veri.

## 3. Anket

**Ne işe yarar?** Bütçenizi, kullanım biçiminizi ve önceliklerinizi toplar. Anket 5 adımdır; üstte "Adım 1 / 5" göstergesi ve ilerleme çubuğu vardır. **İleri** ve **Geri** düğmeleriyle gezinirsiniz.

### Adım 1: Bütçe

![Anket, adım 1](img/user-guide/02-survey-step1-budget.png)

1. **Maksimum bütçe (TL)** alanını doldurun; aşmak istemediğiniz en yüksek tutardır. Örnek: `2.500.000`. Üst sınırınız yoksa bunun yerine **Bütçe sınırım yok** kutusunu işaretleyin; bu durumda araçlar fiyata göre elenmez. Biri zorunludur (\*).
2. İsterseniz **Minimum bütçe (TL)** girin. Belirli bir fiyatın altındaki araçları eler.
3. **İleri**'ye basın.

Tutar yanlışsa (ör. minimum, maksimumdan büyükse) alanın altında kırmızı bir uyarı çıkar.

### Adım 2: Kullanım profili

1. **Birincil kullanım amacı** için bir kutu seçin: Şehir içi, Uzun yol, Karma veya Aile.
2. İsterseniz **Tahmini yıllık kilometre** girin (1.000 – 200.000 km). Yıllık enerji maliyeti bu değerle hesaplanır; boş bırakırsanız uygulama kendi varsayılan değerini kullanır.

### Adım 3: Araç tercihleri

![Anket, adım 3](img/user-guide/03-survey-step3-vehicle.png)

- **Vites tipi**: Fark etmez, Manuel veya Otomatik.
- **Yakıt tipleri** ve **Kasa tipleri**: birden fazla seçebilirsiniz. Hiçbirini seçmezseniz hepsi geçerli sayılır.
- **Minimum koltuk sayısı** (2 – 9): isteğe bağlı.

Bu adımdaki seçimler **kesin kısıttır**: uymayan araçlar listeden çıkarılır. Seçim yapmadığınız alanlar "Fark etmez" sayılır.

### Adım 4: Öncelikler

![Anket, adım 4](img/user-guide/04-survey-step4-priorities.png)

Beş kriter için önem derecesini seçin: **Önemsiz, Düşük, Orta, Yüksek** (varsayılan Orta). **Önemsiz** seçtiğiniz kriter puana hiç katılmaz; beşini de Önemsiz seçerseniz kriterler eşit ağırlıkla sayılır.

| Kriter | Anlamı |
| --- | --- |
| Yakıt ekonomisi | Düşük tüketim ve enerji verimliliği |
| İç hacim | Geniş oturma alanı ve bagaj |
| Performans | Yüksek beygir gücü |
| Bütçe uyumu | Maksimum bütçenin mümkün olduğunca altında kalmak |
| Güvenlik | Euro NCAP güvenlik puanı |

Kısıtlar araçları eler, öncelikler ise kalan araçların **sıralamasını** belirler.

### Adım 5: Onay

![Anket, adım 5](img/user-guide/05-survey-step5-summary.png)

Seçimlerinizin özeti görünür. Bir şeyi değiştirmek için ilgili bölümün yanındaki **Düzenle**'ye basın; o adıma dönersiniz. Her şey doğruysa **Önerileri gör**'e basın; sonuçlar sayfası açılır.

> **Not:** Anket yarıda kalırsa seçimleriniz bu tarayıcı sekmesinde geçici olarak saklanır. Sekmeyi kapatınca silinir.

### Serbest metinle anlatma

Anket sayfasının üstündeki **Serbest metin** sekmesiyle tercihlerinizi kendi cümlelerinizle de anlatabilirsiniz ("1,5 milyona kadar, şehir içinde, otomatik, az yakan bir SUV…").

![Anket, serbest metin](img/user-guide/13-survey-free-text.png)

1. **Yazın:** ne aradığınızı metin alanına yazın (en fazla 2000 karakter).
2. **Tercihleri çıkar**'a basın. "Anladığımız tercihler" kartında metinden çıkarılan değerler ve çıkarma yöntemi görünür.
3. **Eksik soruları cevaplayın:** metinde olmayan bilgiler (ör. bütçe, kullanım, yakıt) için sorular çıkar. İsterseniz "Fark etmez" seçebilirsiniz. **Bütçe zorunludur:** tutarı yazın ya da metne "bütçe sınırım yok" ekleyin. "Anladığımız tercihler" kartı beş önceliğin hepsini gösterir; "Önemsiz" dediğiniz kriter "Önemsiz (0)" olarak görünür.
4. **Onaylayın:** **Onayla ve önerileri göster** sonuçlar sayfasını açar. Her alanı kendiniz ayarlamak isterseniz **Formda düzenle**'ye basın; değerler 5 adımlı forma dolu gelir.

> **Not:** Yapay zekâ kapalıyken ya da ulaşılamazken çıkarma **kural tabanlı** çalışır; kartta "Yöntem: Kural tabanlı" yazar. Yalnızca bilinen ifadeleri tanır, anlaşılmayan bilgiyi boş bırakıp size sorar.

## 4. Sonuçlar

**Ne işe yarar?** Tercihlerinize en uygun **ilk 5 aracı** gösterir. Sayfanın üstünde "Kriterlerinize uyan araç sayısı" yazar (kısıtlara uyan tüm araçlar; ilk 5'ten fazla olabilir ve hepsi aşağıdaki [listede](#tüm-uygun-araçlar-listesi) yer alır).

![Sonuçlar](img/user-guide/06-results.png)

> **Not:** Anket yapmadan Sonuçlar sayfasını açarsanız "Önce anketi doldurun" uyarısı çıkar ve yaklaşık 2 saniye sonra anket sayfasına yönlendirilirsiniz. Beklemek istemezseniz **Ankete git**'e basın.

Her kart şunları içerir:

- **Sıra ve araç adı** (marka, model, versiyon, yıl).
- **Fiyat**: yanındaki "örnek fiyat" etiketi, fiyatın bağlayıcı olmadığını hatırlatır.
- **Skor (0–100)** ve ilerleme çubuğu. Skor, beş kriterin ağırlıklı ortalamasıdır. Altındaki liste her kriterin 0–100 arası puanını gösterir.
- **Kriter sayısı**: skorun altındaki "Puan 5 kriterden 5 tanesiyle hesaplandı" satırı, skorun kaç kriterin verisiyle hesaplandığını gösterir. Verisi olmayan kriter listede "veri yok" yazar ve sayı düşer (ör. "5 kriterden 3 tanesiyle").
- **Yıllık tahmini enerji maliyeti**: yakıt ya da elektrik gideridir.
- **Güçlü yönler** ve **Zayıf yönler**.
- **Açıklama**: aracın neden o sırada olduğunu anlatan kısa metin.

**Karşılaştırmak için:** kartlardaki **Karşılaştır** kutusunu 2 ya da 3 araçta işaretleyin ve alttaki **Seçilenleri karşılaştır** düğmesine basın. 3'ten fazla seçemezsiniz. **Senaryo dene** düğmesi Scenario Lab'a götürür.

### Tüm uygun araçlar listesi

Kartların altında **Tüm uygun araçlar (N)** başlığı vardır; tıklayınca açılır. İlk 5'e girmeyenler dahil kısıtlarınıza uyan **bütün versiyonları** satır satır listeler: sıra numarası, araç adı, skor, fiyat ve 100 km maliyeti. İlk 5'teki araçların satırında **İlk 5'te** rozeti bulunur. Baştaki `#` numarası aracın skor sıralamasındaki yeridir; listeyi yeniden sıralasanız da değişmez.

- **Sırala** menüsüyle listeyi **Önerilen** (skor sırası), **Fiyat (artan)** ya da **100 km maliyeti (artan)** olarak sıralayabilirsiniz. Menü yalnızca bu listeyi değiştirir; yukarıdaki ilk 5 kart aynı kalır.
- 100 km maliyeti olmayan araçlar ("veri yok") bu maliyete göre sıralarken en sona gider ve 0 sayılmaz.
- Listedeki sıra ilk 5'ten farklı görünebilir: ilk 5'te her modelden yalnızca en yüksek puanlı versiyon gösterilir, listede ise bir modelin tüm versiyonları bulunur.
- 100 km maliyeti uygulamanın örnek yakıt ve elektrik fiyatlarıyla hesaplanır.

### Hiç araç çıkmazsa (çelişki raporu)

Kısıtlarınıza uyan araç yoksa boş liste yerine bir rapor görürsünüz:

![Çelişki raporu](img/user-guide/11-results-conflict.png)

- **Neden**: durumun kısa açıklaması.
- **Engelleyen kısıtlar**: sonucu hangi kısıtların boşalttığı (örnekte maksimum bütçe).
- **Esnetme önerileri**: neyi gevşetirseniz kaç araç daha açılacağı (ör. "Bütçenizi 1.460.000 TL seviyesine çıkarırsanız 1 yeni araç seçeneği açılacaktır").
- **Tercihleri düzenle**: anketi yeniden açar.

## 5. Katalog

**Ne işe yarar?** Anket yapmadan tüm araçları gezmenizi, filtrelemenizi ve her aracın veri kaynağını görmenizi sağlar.

![Katalog](img/user-guide/07-catalog.png)

1. Soldaki filtreleri kullanın: **Marka, Yakıt tipi, Kasa tipi, Vites** ve **Fiyat aralığı**. **Filtrele**'ye basın; **Temizle** hepsini sıfırlar.
2. Sonuç sayfa başına 12 araçtır; altta **Önceki / Sonraki** düğmeleri vardır.
3. Karttaki **Detaylar ve kaynaklar**'a basın.

![Araç detayı](img/user-guide/08-catalog-detail.png)

Detay penceresinde teknik değerler, **fiyatın kontrol edildiği tarih** ve **teknik veri ile fiyat kaynağı bağlantıları** bulunur. **Kapat** ile döner veya `Esc` tuşuna basarsınız.

İpucu: Filtreleriniz adres çubuğunda tutulur; adresi kopyalayıp aynı görünümü paylaşabilirsiniz. Detay açıkken adresteki `id=` değeri aracın kimlik numarasıdır; karşılaştırma sayfasında kullanılır.

## 6. Karşılaştırma

**Ne işe yarar?** 2 ya da 3 aracı yan yana koyar.

![Karşılaştırma](img/user-guide/09-compare.png)

**Araç seçmenin iki yolu:**

- Sonuçlar sayfasında araçları işaretleyip **Seçilenleri karşılaştır**'a basmak (en kolayı).
- Karşılaştırma sayfasındaki **Araç kimlikleri** kutusuna kimlikleri virgülle yazmak (ör. `2,6,10`) ve **Karşılaştır**'a basmak. Kutu, 2 ya da 3 geçerli kimlik girilene kadar kapalıdır.

Sayfada şunlar görünür:

- **Tablo**: yıl, kasa, yakıt, vites, fiyat, yıllık enerji maliyeti, tüketim, güç, koltuk, bagaj, Euro NCAP ve kaynak bağlantıları. Her satırda en iyi değer yeşil **En iyi** rozetiyle işaretlenir.
- **Grafikler**: yıllık enerji maliyeti ve fiyat için iki çubuk grafik. Grafikler internetten yüklenen bir bileşenle çizilir; internet yoksa değerler yine tabloda görünür.
- **Varsayımlar**: maliyetin hangi yıllık km, benzin, dizel ve elektrik fiyatıyla hesaplandığı. Hibrit araçların maliyeti benzin fiyatıyla hesaplanır.

**Maliyet nasıl hesaplanır?** `yıllık km ÷ 100 × 100 km tüketimi × birim fiyat`. Yalnızca yakıt/elektrik giderini içerir; sigorta, vergi, bakım ve ikinci el değeri dahil değildir.

## 7. Scenario Lab

**Ne işe yarar?** "Ya yıllık km'm veya önceliklerim değişirse?" sorusunu cevaplar. Sürgüleri oynattıkça sıralama yeniden hesaplanır.

![Scenario Lab](img/user-guide/10-scenario.png)

> Scenario Lab, anketteki tercihlerinizi kullanır. Anket yapmadan açarsanız "Önce anket yapın" mesajıyla ankete yönlendirilirsiniz.

1. **Varsayımlar** bölümünde **Yıllık km**, **Benzin fiyatı** ve **Elektrik fiyatı** sürgülerini ayarlayın. Bunlar yalnızca **yıllık maliyet tahminini** değiştirir.
2. **Öncelik ağırlıkları** bölümünde beş kriteri Önemsiz (0), Düşük (1), Orta (2) veya Yüksek (3) yapın. Önemsiz yaptığınız kriterin payı %0 olur; beşi de Önemsiz ise paylar eşittir. Yanındaki yüzde, o kriterin toplam içindeki payıdır. **Sıralamayı bunlar değiştirir.**
3. **Sıralama: önce / sonra** bölümünde solda ilk durumu (ÖNCE), sağda yeni durumu (SONRA) görürsünüz. Rozetler ne olduğunu hem işaret hem yazıyla söyler: ▲ yükseldi, ▼ düştü, "=" değişmedi, "yeni" ilk 5'e girdi, "✕ ilk 5 dışında" listeden çıktı. Üstteki cümle özetler (ör. "1 araç yükseldi, 1 araç düştü.").
4. **Sıfırla** her şeyi başlangıç değerlerine döndürür.
5. En altta **Başa baş km** kartı vardır: iki araç seçin, daha pahalı olanın düşük enerji maliyetiyle fiyat farkını kaç km sonra kapatacağını görürsünüz. Kapanmıyorsa kart bunu "Kapanmaz" diye açıkça yazar.

## 8. Dil değiştirme (TR/EN)

Menünün sağındaki **dil seçiciden** Türkçe veya English seçin. Sayfa yenilenmeden çevrilir ve seçiminiz bu tarayıcıda hatırlanır.

![İngilizce ana sayfa](img/user-guide/12-home-en.png)

Sayfa açılırken çok kısa süre Türkçe metin görünebilir; bu bilinen bir davranıştır. Çeviri yalnızca arayüzü kapsar; araç adları ve resmî kaynak bağlantıları değişmez.

## 9. Sık karşılaşılan durumlar

**Hiç araç çıkmadı.**
Kısıtlarınız birlikte çok sıkı demektir. [Çelişki raporunu](#hiç-araç-çıkmazsa-çelişki-raporu) okuyun: hangi kısıtın engellediğini ve neyi gevşetirseniz kaç araç açılacağını söyler. En sık neden düşük maksimum bütçedir. **Tercihleri düzenle** ile anketi tekrar doldurun.

**"Veri yok" ne demek?**
O bilgi üreticinin kaynağında yayımlanmamış. AutoMatch eksik değeri **tahmin etmez** ve 0 yazmaz. Tüketimi olmayan bir aracın yıllık maliyeti de "veri yok" görünür; bu durumda Scenario Lab'daki başa baş hesabı da o araç için yapılamaz.

**Fiyatlar güncel mi?**
Hayır, **fiyatlar örnektir**. Üreticinin resmî Türkiye fiyat listesinden alınmıştır ve kartlarda, katalog detayında ve karşılaştırmada **kontrol tarihi** yazar. Satın almadan önce güncel fiyatı mutlaka satıcıdan doğrulayın. Yakıt ve elektrik birim fiyatları da örnek değerlerdir.

**AI kapalıyken ne olur?**
Hiçbir şey bozulmaz. Filtreleme, puanlama ve maliyet hesabı zaten yapay zekâ kullanmadan, aynı kurallarla çalışır; sıralama AI'a bağlı değildir. AI kapalıyken "Açıklama" metinleri hazır bir şablondan üretilir ("… puanla 1. sırada. En güçlü yönleri: …"). AI yalnızca ayarlarda açılırsa (bkz. README, "AI'ı açmak") açıklama metnini yazar.

**Sonuçlar veya Scenario Lab beni ankete geri gönderdi.**
Tercihleriniz bu tarayıcı sekmesinde saklanır. Yeni sekmede ya da sekmeyi kapattıktan sonra anketi yeniden doldurmanız gerekir. Sonuçlar sayfası önce "Önce anketi doldurun" uyarısını gösterir; **Ankete git** düğmesiyle hemen geçebilirsiniz.

**"Öneriler alınamadı" ya da "Katalog yüklenemedi" görüyorum.**
Sunucuya ulaşılamıyor. Sunucunun çalıştığını kontrol edip **Tekrar dene**'ye basın.

## 10. Gizlilik

AutoMatch **kişisel veri istemez**: ad, e-posta, telefon, kimlik ya da hesap yoktur. Anket yalnızca bütçe, kullanım ve araç tercihlerini sorar. Tercihleriniz tarayıcınızın sekme belleğinde tutulur, dil seçiminiz tarayıcıda saklanır. AI açılırsa yalnızca tercihleriniz ve hesaplanmış sonuçlar açıklama için kullanılır.
