# Doğal dil örnek seti (T16)

Serbest metin çıkarıcılarını (kural tabanlı parser T13, yapay zekâ T31) aynı örneklerle ölçmek için
30 elle yazılmış cümle. T36 ablation çalışması bu seti kullanır.

## Dosya ve biçim

`tests/fixtures/nl_samples.json`: 20 Türkçe (`tr-01…tr-20`) ve 10 İngilizce (`en-01…en-10`) örnek.

```json
{
  "id": "tr-03",
  "language": "tr",
  "text": "2M TL'ye kadar ailem için 7 kişilik bir SUV düşünüyorum, bagajı geniş olsun.",
  "expected": {
    "budget_max_try": 2000000,
    "usage_type": "family",
    "min_seats": 7,
    "body_types": ["suv"],
    "priorities": {"interior_space": "high"}
  }
}
```

- `expected` yalnızca cümlede **açıkça geçen** alanları içerir. Olmayan alan "beklenti yok" demektir
  ve puanlanmaz.
- Anahtarlar `PreferenceDraft` alanlarıdır (`language` hariç: dil isteğin parçasıdır, çıkarılmaz).
- `priorities` kısmi olabilir; her kriter ayrı bir alan olarak puanlanır (`priorities.safety` gibi).
- `"transmission": null` ve `"annual_km": null` "tercih yok / bu bir yıllık km değil" beklentisidir;
  çıkarıcı bu alanı boş döndürmelidir. Yalnızca reddetme içeren cümlelerde
  `fuel_types` / `body_types` reddedilmeyen tüm seçenekleri bekler (olumsuzluk örnekleri).
- `fuel_types` ve `body_types` küme olarak karşılaştırılır (sıra önemsiz).
- Beklentiler cümleye bakılarak elle yazılmıştır, parser çıktısından kopyalanmamıştır.
- Örnekler bilerek zor karışım içerir: farklı bütçe yazımları (`1,5 milyon`, `800 bin`, `2M`, aralık),
  yazıyla sayı, argo, olumsuzluk, düzeltme (`otomatik değil manuel olsun`), dolaylı ifade
  (`kalabalık bir aileyiz`), yazım hatası ve ekler, çok kısa ve çok uzun cümleler.

## Yükleme ve değerlendirme (`tests/nl_samples.py`)

```python
from tests.nl_samples import evaluate, load_nl_samples

samples = load_nl_samples()          # 30 örnek; load_nl_samples("tr") yalnızca Türkçe
report = evaluate(samples, lambda text: my_extractor(text))   # text -> PreferenceDraft
print(report.summary())              # TR/EN doğruluğu, alan bazında döküm, yanlışlar
report.accuracy(), report.accuracy("tr"), report.accuracy("en")
report.wrong()                       # [FieldResult(sample_id, field, expected, actual, ...)]
```

`predict`, metni alıp `PreferenceDraft` döndüren herhangi bir fonksiyondur. AI yolu için
`extract_preference(...)` sonucunun `.preference` alanını (ve `None` dönerse boş bir
`PreferenceDraft()`) döndüren küçük bir sarmalayıcı yeterlidir. `report.unexpected`, beklentisi
olmadığı halde çıkarıcının doldurduğu alanları listeler; doğruluğu etkilemez.

## Kural tabanlı parser ölçümü

`tests/test_nl_samples.py` parser'ı tüm örneklerde çalıştırır. Eşikler: **genel ≥ %92, TR ≥ %90,
EN ≥ %88** (bir-iki alanlık dalgalanmaya pay bırakır). Özeti görmek için `pytest tests/test_nl_samples.py -s`.

| | doğru / toplam | doğruluk |
|---|---|---|
| Tümü | 97 / 102 | %95,1 |
| TR | 63 / 66 | %95,5 |
| EN | 34 / 36 | %94,4 |

Alan bazında yalnızca `budget_max_try` hatalı (21 / 26); diğer tüm alanlar tam doğru. Beklenti dışı
alan doldurma yok.

### Bilinen zayıflık: yazıyla ve argo bütçe

| id | cümlede | beklenen | gelen |
|---|---|---|---|
| tr-05 | "bir buçuk milyon" | 1500000 | `None` |
| tr-09 | "yüz elli bin lira" | 150000 | `None` |
| tr-15 | "bi 2 milyonum var" | 2000000 | `None` |
| en-02 | "like 2 mil" | 2000000 | `None` |
| en-07 | "one and a half million" | 1500000 | `None` |

Parser rakamla yazılmış sayıları okur; yazıyla sayılar ve `mil` gibi kısaltmalar tanınmaz. Parser
yanlış değer üretmez, bütçeyi boş bırakır ve `missing_fields`'e düşer, yani kullanıcıya sorulur.
`test_rule_parser_never_returns_wrong_budget_silently` bunu güvence altına alır. Bu görevde parser
değiştirilmedi; iyileşirse eşikler yükseltilmelidir.

## T36 için not

Orhan'ın AI yolundaki `numbers_mentioned` kontrolü (`app/ai/extraction.py`, bütçe/km/koltuk
sayılarının kullanıcı metninde geçmesini ister) de yazıyla sayıları tanımıyor: "bir buçuk milyon",
"yüz elli bin" ve "one and a half million" için boş küme, "like 2 mil" için yalnızca `{2}` döner
(`mil` çarpan olarak bilinmiyor). Bu yüzden bu örneklerde AI doğru bütçeyi bulsa bile
`_validate_draft` alanı "dayanaksız" sayıp düşürür ve `missing_fields`'e yazar. Bu örneklerde AI'ın
bütçe doğruluğu düşük çıkarsa neden modelin değil, grounding kontrolünün olabilir; ablation
sonuçlarını yorumlarken bunu ayırın. "bi 2 milyonum var" ise `{2000000}` döndürdüğü için geçer.
