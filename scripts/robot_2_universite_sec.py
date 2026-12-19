"""Robot, adım 2: rapora git, üniversite penceresini aç, bir üniversiteyi seç
ve seçimin gerçekten kaydolduğunu doğrula. (Henüz rapor getirmiyor.)"""
import re
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

# robot_1 aynı klasörde olduğu için doğrudan içe aktarabiliriz.
from robot_1_rapora_git import rapora_git, teshis

UNIVERSITE = "BURSA ULUDAĞ ÜNİVERSİTESİ"
EKRAN_RESMI = Path(__file__).parent / "secim_ekrani.png"


def universite_sec(sayfa, ad):
    # 1) "Üniversite Seçiniz" butonu seçim penceresini açar.
    sayfa.get_by_role("button", name="Üniversite Seçiniz").click()
    pencere = sayfa.locator(".z-window-modal")  # ZK'nın modal pencere sınıfı
    pencere.wait_for(timeout=15000)

    # 2) Listede yazısı tam olarak `ad` olan satırı bul, satırın onay kutusunu tıkla.
    #    Arama kutusunu kullanmıyoruz: liste zaten tüm üniversiteleri içeriyor
    #    ve arama kutusu listeyi süzmedi.
    desen = re.compile(rf"^\s*{re.escape(ad)}\s*$")
    satir = pencere.locator("tr.z-listitem", has_text=desen)
    satir.locator(".z-listitem-checkbox").click()

    # 3) "Seç" butonu seçimi onaylar ve pencereyi kapatır.
    pencere.get_by_role("button", name="Seç", exact=True).click()
    pencere.wait_for(state="hidden", timeout=15000)

    # 4) DOĞRULAMA: seçim sunucuya ulaştıysa üniversite adı soldaki
    #    "Seçilmiş Üniversiteler" panelinde görünür. Pencere kapandığı için
    #    bu yazı başka bir yerde olamaz. Görünmezse TimeoutError ile durur.
    sayfa.get_by_text(ad).first.wait_for(timeout=10000)


def main():
    with sync_playwright() as p:
        tarayici = p.chromium.launch(headless=False, slow_mo=400)
        sayfa = tarayici.new_page(viewport={"width": 1400, "height": 900})

        try:
            rapora_git(sayfa)
            print("Rapor sayfası açıldı.")
            universite_sec(sayfa, UNIVERSITE)
            print(f"Seçim kaydoldu: {UNIVERSITE}")
            sayfa.screenshot(path=str(EKRAN_RESMI))
            print("Ekran görüntüsü:", EKRAN_RESMI)
            sayfa.wait_for_timeout(8000)
        except PlaywrightTimeout as hata:
            print("Robot beklediği öğeyi bulamadı:", str(hata).splitlines()[0])
            teshis(sayfa)
            sayfa.wait_for_timeout(10000)
        finally:
            tarayici.close()


if __name__ == "__main__":
    main()
