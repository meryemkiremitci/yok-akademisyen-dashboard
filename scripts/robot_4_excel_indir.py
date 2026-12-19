"""Robot, adım 4: bir üniversite için raporu getir, Excel'i otomatik indir ve doğrula."""
import re
from pathlib import Path

import pandas as pd
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from robot_1_rapora_git import rapora_git, teshis
from robot_2_universite_sec import UNIVERSITE, universite_sec
from robot_3_raporu_getir import raporu_getir

HAM_KLASOR = Path(__file__).parent.parent / "data" / "raw"


def dosya_adi(universite):
    """Üniversite adından Windows'ta güvenli bir dosya adı üretir.
    \\w Türkçe harfleri de kapsar; boşluk, virgül gibi her şey '_' olur."""
    return re.sub(r"[^\w-]+", "_", universite).strip("_") + ".xls"


def excel_indir(sayfa, universite):
    hedef = HAM_KLASOR / dosya_adi(universite)

    # expect_download: bu blokta bir indirme başlarsa yakalar.
    # Butona basmadan ÖNCE kurulmalı, yoksa indirme başladığında robot haberdar olmaz.
    with sayfa.expect_download(timeout=120000) as indirme_bilgisi:
        sayfa.get_by_role("button", name="Excel Çıktısı").click()
    indirme_bilgisi.value.save_as(hedef)
    return hedef


def excel_dogrula(yol):
    """İndirilen Excel'in eksiksiz olduğunu üç bağımsız kontrolle doğrular.

    Excel'de iki başlık satırı, veri satırları ve en sonda bir 'TOPLAM' satırı var.
    Sayılar Excel'e metin olarak yazıldığı için önce sayıya çeviriyoruz.
    Dönüş: (veri satırı sayısı, {kontrol adı: geçti mi})
    """
    tablo = pd.read_excel(yol, header=None, engine="calamine")
    govde = tablo.iloc[2:]  # 2 başlık satırını at
    toplam_satiri = govde[govde[0] == "TOPLAM"]
    veri = govde[govde[0] != "TOPLAM"]

    sayilar = veri.iloc[:, 5:23].apply(pd.to_numeric)  # 18 sayı sütunu (6 grup x E/K/T)
    rapor_toplami = pd.to_numeric(toplam_satiri.iloc[0, 5:23])

    kontroller = {
        # 1) Tam bir TOPLAM satırı olmalı.
        "tek TOPLAM satırı var": len(toplam_satiri) == 1,
        # 2) Veri satırlarının toplamı, raporun kendi TOPLAM satırıyla aynı olmalı.
        #    Sayfa kaçırılırsa ya da satır eksik inerse bu kontrol bozulur.
        "satır toplamı = TOPLAM satırı": bool((sayilar.sum() == rapor_toplami).all()),
        # 3) Her satırda toplam (T) = erkek (E) + kadın (K) olmalı.
        "her satırda T = E + K": all(
            bool((sayilar.iloc[:, i] + sayilar.iloc[:, i + 1] == sayilar.iloc[:, i + 2]).all())
            for i in range(0, 18, 3)
        ),
    }
    return len(veri), kontroller


def main():
    HAM_KLASOR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        tarayici = p.chromium.launch(headless=False, slow_mo=400)
        sayfa = tarayici.new_page(viewport={"width": 1400, "height": 900})

        try:
            rapora_git(sayfa)
            universite_sec(sayfa, UNIVERSITE)
            print(f"Seçim kaydoldu: {UNIVERSITE}")
            raporu_getir(sayfa)
            print("Rapor yüklendi.")

            yol = excel_indir(sayfa, UNIVERSITE)
            print("Excel indirildi:", yol)
            print("Dosya boyutu (bayt):", yol.stat().st_size)
            satir_sayisi, kontroller = excel_dogrula(yol)
            print(f"Veri satırı: {satir_sayisi} (+1 TOPLAM satırı; ekrandaki sayı 419 idi)")
            for ad, gecti in kontroller.items():
                print(("  TAMAM " if gecti else "  HATA  ") + ad)
            sayfa.wait_for_timeout(3000)
        except PlaywrightTimeout as hata:
            print("Robot beklediği öğeyi bulamadı:", str(hata).splitlines()[0])
            teshis(sayfa)
            sayfa.wait_for_timeout(10000)
        finally:
            tarayici.close()


if __name__ == "__main__":
    main()
