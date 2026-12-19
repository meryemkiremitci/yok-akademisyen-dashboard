"""Robot, adım 3 (inceleme): raporu getir, yüklenmesini bekle ve sayfanın kodunu kaydet.
Amaç henüz tabloyu okumak değil; tablonun kodda nasıl göründüğünü görmek."""
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from robot_1_rapora_git import rapora_git, teshis
from robot_2_universite_sec import UNIVERSITE, universite_sec

PROJE = Path(__file__).parent.parent
HTML_YOLU = PROJE / "data" / "raw" / "_inceleme_rapor.html"
EKRAN_RESMI = Path(__file__).parent / "rapor_ekrani.png"


def raporu_getir(sayfa):
    sayfa.get_by_role("button", name="Raporu Getir").click()

    # Site rapor hazırlanırken "Bekleyiniz..." göstergesi çıkarıyor.
    # Önce göstergenin belirmesini, sonra kaybolmasını bekliyoruz.
    # İlk bekleme try içinde: rapor çok hızlı gelirse göstergeyi hiç yakalayamayabiliriz.
    gosterge = sayfa.get_by_text("Bekleyiniz").first
    try:
        gosterge.wait_for(state="visible", timeout=5000)
    except PlaywrightTimeout:
        pass
    gosterge.wait_for(state="hidden", timeout=180000)  # en fazla 3 dakika


def main():
    with sync_playwright() as p:
        tarayici = p.chromium.launch(headless=False, slow_mo=400)
        sayfa = tarayici.new_page(viewport={"width": 1400, "height": 900})

        try:
            rapora_git(sayfa)
            universite_sec(sayfa, UNIVERSITE)
            print(f"Seçim kaydoldu: {UNIVERSITE}")

            raporu_getir(sayfa)
            print("Rapor yüklendi.")

            HTML_YOLU.write_text(sayfa.content(), encoding="utf-8")
            sayfa.screenshot(path=str(EKRAN_RESMI), full_page=True)
            print("Sayfa kodu kaydedildi:", HTML_YOLU)
            print("Ekran görüntüsü:", EKRAN_RESMI)
            print("Sayfadaki <tr> sayısı:", sayfa.locator("tr").count())
            sayfa.wait_for_timeout(8000)
        except PlaywrightTimeout as hata:
            print("Robot beklediği öğeyi bulamadı:", str(hata).splitlines()[0])
            teshis(sayfa)
            sayfa.wait_for_timeout(10000)
        finally:
            tarayici.close()


if __name__ == "__main__":
    main()
