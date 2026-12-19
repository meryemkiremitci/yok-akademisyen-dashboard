# YÖK Akademik (akademik.yok.gov.tr) notları

Amaç: botta ve arayüzde "bu birimin akademisyenlerini görmek için tıklayın" linki vermek.
Bu sitede kişi verisi tutmuyoruz; yalnızca resmî sayfaya yönlendiriyoruz.

## Arama linki
```
https://akademik.yok.gov.tr/search-results?category=academics&filters=<JSON, URL-encoded>
```
JSON içinde en fazla üç filtre var: `univId`, `facultyId`, `departmentId`. Her biri
`{"value": <kod>, "matchMode": "equals", "displayValue": <ad>}` biçiminde.
Kodlar "şifreli" metinler (örn. `mungc_wImXp8o3V7sK5pHQ`), addan türetilemez.

## Kodları veren servis (site kendi menüsünü bununla dolduruyor)
| Düzey | Adres | Not |
|---|---|---|
| Üniversite | `/api/genel/birim-list?listVal=1` | 209 kayıt, tek çağrı |
| Fakülte/birim | `/api/genel/birim-list?listVal=2&q=<üniversite kodu>` | merkezler ve enstitüler de dahil (Uludağ: 71) |
| Bölüm | `/api/genel/birim-list?listVal=3&q=<fakülte kodu>` | |

Cevap: `{"data": [{"label": ad, "value": kod, ...}], ...}`.
Doğrulandı (19.12.2026): Uludağ, Mühendislik Fakültesi ve Bilgisayar Mühendisliği Bölümü kodları
elle kopyalanan linkle birebir aynı çıktı.
(Ayrıca `/api/university/universityNameList` var ama sayısal kod veriyor; link için işe yaramıyor.)

## Kod
`scripts/yokakademik.py`: `birim_listesi()`, `arama_linki(univ, fakulte, bolum)` ve üniversite kodlarını
`data/processed/yokakademik_universiteler.json` dosyasına kaydeden komut satırı.

## Tasarım kararı
- Üniversite kodları (209) önceden kaydedilir.
- Fakülte ve bölüm kodları istek anında sorulur ve önbelleğe alınır (binlerce kod önceden toplanmaz).
- Tarayıcıdaki JS bu servisi doğrudan çağıramayabilir (CORS); çağrıyı Flask sunucusu yapmalı.
- Ad eşleşmesi: bizim adlarımız (İstatistik Portalı) ile buradaki adlar her yerde aynı olmayabilir;
  eşleşmezse bot üst düzey linke (veya ana sayfaya) düşmeli, yanlış birime göndermemeli.
- Yayına açmadan önce sitenin kullanım koşullarına bakılmalı (otomatik istek konusu).
