# Site notları: istatistik.yok.gov.tr

Robotu yazarken bilmemiz gereken, siteyi incelerken öğrendiğimiz şeyler (19.12.2026).

## Rapora ulaşma
- Giriş gerekmiyor. (Sayfada "e-Devlet ile Giriş" butonu var ama rapor onsuz açılıyor.)
- Yol: Öğretim Elemanı İstatistikleri > Öğretim Elemanı Sayıları > **Birim Bazında Öğretim Elemanı Sayıları**
- Menü bağlantıları `javascript:;` ile çalışıyor, adres çubuğundan doğrudan açılmıyor. Robot menüden tıklayarak gidecek.

## Site nasıl çalışıyor
- Site **ZK** çerçevesiyle yapılmış. Tüm tıklamalar tek bir `/zkau` adresine, oturuma bağlı mesajlarla gidiyor.
- Bu yüzden istekleri `requests` ile taklit etmek yerine tarayıcıyı süren robot (Playwright) kullanıyoruz.
- Sayfa genişliği değişince menü konumları kayıyor. Robot koordinatla değil, öğe metniyle/seçiciyle tıklamalı.

## Filtreler (rapor sayfasındaki butonlar)
Üniversite Türü, Üniversite, Birim Grubu, Bölüm, Anabilim Dalı, **Raporu Getir**, **Excel Çıktısı**
- Seçilen filtreler sol panelde listelenir (Seçilmiş Üniversiteler, Birim Grubu, Bölümler...). Önceki seçimler **kalıcıdır**, yeni tur öncesi temizlenmeli (her satırın yanında "Sil" butonu var).
- "Üniversite Seçiniz" bir pencere açar: arama kutusu, her üniversite için onay kutusu, "Seç" butonu. Hiçbir şey seçmeden çıkmak = tüm üniversiteler.

## Tablo yapısı
- Kimlik sütunları: Üniversite Adı, Üniversite Türü (DEVLET/VAKIF), Fakülte/YO/MYO Adı, Bölüm Adı, Anabilim Dalı/Program Adı
- Sonra 6 grup: Profesör, Doçent, Doktor Öğretim Üyesi, Öğretim Görevlisi, Araştırma Görevlisi, Genel Toplam. Her grup E / K / T (erkek / kadın / toplam).
- Ekrandaki tablo yatay kaydırmalı (sağ tarafta kalan sütunlar görünmeyebilir).
- Son satır "TOPLAM" bir veri satırı değil, atılmalı.
- Rapor ekranında "19.12.2026 tarihli verilerdir" yazıyor: güncel anlık görüntü.

## Excel çıktısıyla ilgili
- `.xls` formatı: en fazla yaklaşık 65 bin satır (tahmin), bu yüzden tüm Türkiye tek seferde çıkmayabilir.
- Excel'de sayılar **metin** olarak yazılıyor ('1' gibi). Temizlerken sayıya çevir (`pd.to_numeric`).
- Robot ekrandan okuduğu için bu sınırlar bizi ilgilendirmiyor, ama doğrulamada Excel'i kullanıyoruz.

## Rapor tablosu sayfalı (robot incelemesi)
- Ekrandaki tablo bir ZK listbox ve **sayfalı**: 10 satır/sayfa. Örnek: BURSA ULUDAĞ ÜNİVERSİTESİ = 419 satır, 42 sayfa ("[ 1 - 10 / 419 ]").
- Her veri satırı 23 hücre: 5 kimlik + 18 sayı (6 grup x E/K/T). Excel ile aynı yapı.
- Soldaki "Seçilmiş Üniversiteler" paneli seçimi gösterir; seçim kaydolmuşsa orada üniversite adı + "Sil" butonu çıkar. Robot bunu doğrulama için kullanıyor.
- Rapor hazırlanırken "Bekleyiniz..." göstergesi çıkıyor. Robot bunun kaybolmasını bekler.
- Üniversite seçim penceresi (`.z-window-modal`): satırlar `tr.z-listitem`, onay kutusu `.z-listitem-checkbox`, "Seç" butonu. Arama kutusu listeyi süzmüyor, gerek de yok.
- Tüm üniversite adları bu pencerenin listesinden okunabilir (~200 satır; bazı MYO/enstitü adları da var).
- Her üniversiteden önce sayfa yeniden yüklenmeli (önceki seçim/filtre kalıntısı olmasın).
- Sahte (JS) tıklama seçimi sunucuya ulaştırmıyor, gerçek fare tıklaması (Playwright) gerekiyor.
