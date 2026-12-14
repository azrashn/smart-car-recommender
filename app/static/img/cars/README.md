# Araç fotoğrafları (isteğe bağlı)

Katalog kartları, burada **lisansı uygun** bir fotoğraf varsa onu gösterir; yoksa SVG silüeti gösterir.
Fotoğraf yokken hiçbir görsel isteği yapılmaz.

## Nasıl eklenir
1. Fotoğrafı bu klasöre koyun (ör. `hyundai-i20.jpg`, yatay, ~800×450 px, en fazla ~120 KB; `webp` de olur).
2. `manifest.json` içine **marka-model** anahtarıyla ekleyin (küçük harf, Türkçe karakter ve boşluk yok):

```json
{
  "images": {
    "hyundai-i20": { "file": "hyundai-i20.jpg", "credit": "Foto: Yazar Adı, CC BY-SA 4.0, Wikimedia Commons" }
  }
}
```

Bir model için tek fotoğraf yeterlidir; tüm donanım/motor satırları aynı fotoğrafı kullanır.

## Kurallar
- Yalnızca yeniden kullanım lisansı belli kaynaklardan alın (ör. Wikimedia Commons CC BY / CC BY-SA, üreticinin basın kiti
  koşulları izin veriyorsa). Başka sitelerden kopyalamayın, hotlink yapmayın.
- `credit` alanı zorunludur ve lisans/yazar bilgisini içerir; kartta ipucu olarak gösterilir. Lisansı `docs/` altına da not edin.
- Dosyaları repoya ekleyin (dış sunucudan çekilmez); `app/static` dışına çıkmayın.
