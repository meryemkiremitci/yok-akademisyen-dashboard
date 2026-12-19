"""Robot, adım 1: siteyi aç ve 'Birim Bazında Öğretim Elemanı Sayıları' raporuna git."""
import re
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

SITE = "https://istatistik.yok.gov.tr/"
HATA_RESMI = Path(__file__).parent / "hata_ekrani.png"


def menu_tikla(sayfa, metin):
    """Menüde yazısı tam olarak `metin` olan <a> bağlantısını bulup tıklar.

    Neden rol yerine <a> + yazı? Menü öğeleri <a href="javascript:;"> olarak yazılmış.
    Doğrudan etiketi ve görünen yazıyı kullanmak, tarayıcının 'erişilebilirlik rolü'
    hesabına bağımlı olmaktan daha sağlam.
    Neden regex (^...$)? has_text normalde 'içerir' arar. "Öğretim Elemanı Sayıları" yazısı
    "Anabilim Dalı İsmine Göre Öğretim Elemanı Sayıları" içinde de geçtiği için
    tam eşleşme istiyoruz.
    """
    desen = re.compile(rf"^\s*{re.escape(metin)}\s*$")
    sayfa.locator("a", has_text=desen).click(timeout=15000)


def rapora_git(sayfa):
    sayfa.goto(SITE)

    # Menü üç basamaklı: ana başlık > alt başlık > rapor.
    menu_tikla(sayfa, "Öğretim Elemanı İstatistikleri")
    menu_tikla(sayfa, "Öğretim Elemanı Sayıları")
    menu_tikla(sayfa, "Birim Bazında Öğretim Elemanı Sayıları")

    # Rapor sayfası geldi mi? "Raporu Getir" butonu görünene kadar en fazla 20 sn bekle.
    sayfa.get_by_role("button", name="Raporu Getir").wait_for(timeout=20000)


def teshis(sayfa):
    """Bir şey ters giderse robotun ne gördüğünü ekrana yazar ve resmini kaydeder."""
    print("--- TEŞHİS ---")
    print("Sayfa başlığı:", sayfa.title())
    print("Adres:", sayfa.url)
    sayfa.screenshot(path=str(HATA_RESMI), full_page=True)
    print("Ekran görüntüsü kaydedildi:", HATA_RESMI)
    metinler = [m.strip() for m in sayfa.locator("a").all_inner_texts() if m.strip()]
    print("Sayfadaki bağlantılar (ilk 20):", metinler[:20])


def main():
    with sync_playwright() as p:
        # headless=False: tarayıcı penceresi açık, robotu izleyebilirsin.
        # slow_mo=400: her işlem arasına 0,4 sn koyar.
        tarayici = p.chromium.launch(headless=False, slow_mo=400)
        sayfa = tarayici.new_page(viewport={"width": 1400, "height": 900})

        try:
            rapora_git(sayfa)
            print("Rapor sayfası açıldı.")
        except PlaywrightTimeout as hata:
            print("Robot beklediği öğeyi bulamadı:", str(hata).splitlines()[0])
            teshis(sayfa)
            sayfa.wait_for_timeout(10000)  # pencereye bakabilmen için açık kalsın
        else:
            sayfa.wait_for_timeout(5000)
        finally:
            tarayici.close()


if __name__ == "__main__":
    main()
