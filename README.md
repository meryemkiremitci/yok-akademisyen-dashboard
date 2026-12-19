# YÖK Akademisyen Dashboard

Bir üniversite seçildiğinde o üniversitedeki akademisyenlerin unvan ve cinsiyet dağılımını gösteren dashboard.

## Veri kaynağı

- YÖK İstatistik Portalı, "Birim Bazında Öğretim Elemanı Sayıları Raporu" (https://istatistik.yok.gov.tr)
- Veri bir **robot** (Playwright) ile toplanır: robot her üniversite için raporu getirir, "Excel Çıktısı" butonuyla Excel'i **otomatik indirir** ve pandas ile okur. (Ekrandaki tablo 10'ar satırlık sayfalarla geldiği için ekrandan okumak çok yavaş olurdu.)
- Veri toplu sayılardır (kişi bazlı veri yok). Dashboard'da kaynak ve tarih belirtilir.
- Not: Veriler üniversitelerin YÖKSİS'e girdiği kayıtlara dayanır, üniversitelerin kendi kayıtlarından küçük farklar olabilir.
- Sitenin yapısı ve robot için notlar: `docs/site-notlari.md`

## Klasör yapısı

```
data/raw/        Robotun indirdiği ham Excel'ler (üniversite başına bir dosya)
data/referans/   Elle indirilmiş Excel'ler, sadece robotun doğruluğunu kontrol etmek için
data/processed/  Temizlenmiş tek tablo (akademisyenler.csv)
docs/            Site notları ve proje belgeleri
scripts/         Robot ve temizleme betikleri
app/             Backend (Flask API)
frontend/        Arayüz (HTML + JavaScript + CSS (grafikler kütüphanesiz, düz HTML/CSS ile çiziliyor))
```

## Plan

1. **Robot ile veri toplama** (Playwright, ekrandan tablo okuma)
   - 1a. Tek üniversiteyle deneme: indirilen Excel'in satır sayısını ekrandaki toplamla karşılaştırma (Uludağ: 419)
   - 1b. Tüm üniversitelere yayma (üniversite başına bir tur, her tur temiz sayfayla, kaldığı yerden devam)
2. **Temizleme betiği:** ham CSV'ler -> tek temiz tablo (üniversite, fakülte, bölüm, unvan, cinsiyet, sayı)
3. **Hesaplamalar** (pandas) ve rakamların doğrulanması
4. **API** (Flask + SQLite)
5. **Arayüz** (dropdown, kartlar, grafikler)
6. Ek özellikler (karşılaştırma, bölüm arama)

## Kararlar

- Veri toplama: Playwright (Python), tarayıcıyı süren robot. Site ZK çerçevesiyle yapıldığı için istek taklidi yerine bu yol.
- Tabloyu ekrandan okumak yerine robot Excel'i indirir: tablo sayfalı (10 satır/sayfa, Uludağ'da 42 sayfa), tüm üniversiteler için tahminen saatler sürerdi.
- Robot üniversite başına tek tur yapar, turlar arasında bekler, hata olan üniversiteleri kaydedip sonda tekrar dener.
- Robot e-Devlet girişini yapmaz (rapor girişsiz açılıyor).
- Mimari: Flask + SQLite
- Arayüz: düz HTML + JavaScript + CSS (grafikler kütüphanesiz, düz HTML/CSS ile çiziliyor)
- Gösterilecek en alt seviye: fakülte ve bölüm (anabilim dalı gösterilmez, küçük sayılar kişiyi tanımlayabilir)
- Bölüm toplamı çok küçükse (5'ten az) cinsiyet kırılımı gizlenir
- Tek kaynak YÖK verisi; üniversite sitelerine gidilmez (tutarlılık ve kişisel veri nedeniyle)

## Durum

- [x] Proje iskeleti
- [x] Site incelemesi (`docs/site-notlari.md`)
- [x] Robot ortamı kurulumu (Python + Playwright)
- [x] Robot adım 1-3: rapora git, üniversite seç (doğrulamalı), raporu getir
- [x] Robot adım 4: tek üniversite için Excel'i otomatik indir ve doğrula (3 kontrol: tek TOPLAM, satır toplamı = TOPLAM, T = E + K)
- [x] Robot: tüm üniversiteler (`scripts/robot_5_tum_universiteler.py`; 206 üniversite verisi + 1 boş: ANKA Teknoloji; listede toplam 207 ad, portalda kayıtlı personel yok)
- [ ] Temizleme betiği
- [x] YÖK Akademik link altyapısı: `scripts/yokakademik.py`, notlar `docs/yok-akademik-notlari.md` (üniversite kodlarını kaydetmek için betiği bir kez çalıştır)
- [ ] API
- [x] Arayüz ilk sürüm (`frontend/`): `scripts/frontend_veri_uret.py` → `frontend/veri.js`; `index.html` dosyasını çift tıklayarak aç. Şu an yalnızca Uludağ verisi var.
- [x] Arayüz 2. sürüm: kurum türü filtresi (devlet/vakıf/MYO), arama kutusu (Türkçe harfe duyarsız, ODTÜ/İTÜ gibi kısaltmalar), küçük seçim uyarısı (<100 kişi), bölümsüz birimler "(Doğrudan birime bağlı)" etiketiyle
