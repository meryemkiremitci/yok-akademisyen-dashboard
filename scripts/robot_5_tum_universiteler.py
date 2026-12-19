"""Robot, adım 5: tüm üniversiteler için Excel'i indir, doğrula, kaydet.

Kullanım (proje klasöründe, .venv açıkken):
  python scripts/robot_5_tum_universiteler.py --liste          # yalnızca üniversite listesini oku ve kaydet
  python scripts/robot_5_tum_universiteler.py --en-fazla 3     # ilk 3 eksik üniversiteyle dene
  python scripts/robot_5_tum_universiteler.py                  # hepsi (arka planda, pencere açmadan)
  python scripts/robot_5_tum_universiteler.py --izle           # tarayıcı penceresi açık, izleyerek

Tasarım:
- Devam edilebilir: geçerli bir Excel zaten varsa o üniversite atlanır. Yarıda kesilirsen
  yeniden çalıştırman yeter.
- Her üniversite temiz bir tarayıcı oturumunda (yeni 'context') indirilir; eski filtre/seçim kalmaz.
- Önce geçici dosyaya indirilir, doğrulama geçerse asıl adına taşınır. Yani asıl adıyla duran
  her dosya doğrulanmıştır.
- Hata alanlar sonda bir tur daha denenir; yine olmazsa data/raw/_robot_durum.json'a yazılır.
"""
import argparse
import json
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from robot_1_rapora_git import rapora_git
from robot_2_universite_sec import universite_sec
from robot_3_raporu_getir import raporu_getir
from robot_4_excel_indir import HAM_KLASOR, dosya_adi, excel_dogrula, excel_indir

LISTE_YOLU = HAM_KLASOR / "_universite_listesi.json"
DURUM_YOLU = HAM_KLASOR / "_robot_durum.json"
GECICI_AD = "_indirilen.xls"


class BosUniversite(Exception):
    """Raporda hiç veri satırı yok, yalnızca sıfırlardan oluşan TOPLAM satırı var."""


def bos_mu(yol):
    """True: dosyada veri satırı yok ve TOPLAM satırı tamamen sıfır (kayıtlı personel yok)."""
    import pandas as pd
    govde = pd.read_excel(yol, header=None, engine="calamine").iloc[2:]
    veri = govde[govde[0] != "TOPLAM"]
    toplam = govde[govde[0] == "TOPLAM"]
    if len(veri) or len(toplam) != 1:
        return False
    sayilar = pd.to_numeric(toplam.iloc[0, 5:23], errors="coerce").fillna(0)
    return bool((sayilar == 0).all())


def ilk_satir(hata):
    """Uzun Playwright hata metninden yalnızca ilk satırı al."""
    metin = str(hata).strip().splitlines()
    return metin[0] if metin else type(hata).__name__


def universite_listesi_oku(tarayici):
    """Seçim penceresindeki tüm üniversite adlarını okur."""
    baglam = tarayici.new_context(viewport={"width": 1400, "height": 900})
    sayfa = baglam.new_page()
    try:
        rapora_git(sayfa)
        sayfa.get_by_role("button", name="Üniversite Seçiniz").click()
        pencere = sayfa.locator(".z-window-modal")
        pencere.wait_for(timeout=15000)
        satirlar = pencere.locator("tr.z-listitem")
        satirlar.first.wait_for(timeout=15000)
        adlar = []
        for ham in satirlar.all_inner_texts():
            ad = re.sub(r"\s+", " ", ham).strip()
            if ad and ad not in adlar:  # sırayı koru, tekrarı at
                adlar.append(ad)
        return adlar
    finally:
        baglam.close()


def liste_al(tarayici, yenile):
    if LISTE_YOLU.exists() and not yenile:
        return json.loads(LISTE_YOLU.read_text(encoding="utf-8"))
    adlar = universite_listesi_oku(tarayici)
    LISTE_YOLU.write_text(json.dumps(adlar, ensure_ascii=False, indent=1), encoding="utf-8")
    return adlar


def zaten_gecerli(universite):
    """Asıl adıyla duran dosya var mı ve hâlâ doğrulanıyor mu?"""
    yol = HAM_KLASOR / dosya_adi(universite)
    if not yol.exists():
        return False
    try:
        _, kontroller = excel_dogrula(yol)
        return all(kontroller.values())
    except Exception:
        return False


def tek_universite(tarayici, universite):
    """Bir üniversiteyi indirir ve doğrular. Başarısızlıkta Exception fırlatır."""
    baglam = tarayici.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
    sayfa = baglam.new_page()
    try:
        rapora_git(sayfa)
        universite_sec(sayfa, universite)
        raporu_getir(sayfa)

        # Önce geçici dosyaya indir (excel_indir dosya adını üniversiteden üretir,
        # o yüzden indirmeyi burada kendimiz yapıyoruz).
        gecici = HAM_KLASOR / GECICI_AD
        with sayfa.expect_download(timeout=120000) as bilgi:
            sayfa.get_by_role("button", name="Excel Çıktısı").click()
        bilgi.value.save_as(gecici)

        if bos_mu(gecici):
            raise BosUniversite()

        satir, kontroller = excel_dogrula(gecici)
        basarisiz = [ad for ad, gecti in kontroller.items() if not gecti]
        if basarisiz:
            raise ValueError("doğrulama geçmedi: " + ", ".join(basarisiz))

        # 4. kontrol: dosyadaki tüm satırlar seçtiğimiz üniversiteye ait mi?
        import pandas as pd
        adlar = set(pd.read_excel(gecici, header=None, engine="calamine").iloc[2:, 0].dropna())
        adlar.discard("TOPLAM")
        if adlar != {universite}:
            raise ValueError(f"dosyada beklenmeyen üniversite adları: {sorted(adlar)[:3]}")

        os.replace(gecici, HAM_KLASOR / dosya_adi(universite))  # doğrulandı, asıl adına taşı
        return satir
    finally:
        baglam.close()


def tur_at(tarayici, bekleyenler, sonuc, bas_no, toplam, nazik_bekleme):
    hatalilar = []
    for i, universite in enumerate(bekleyenler, start=1):
        etiket = f"[{bas_no + i - 1}/{toplam}] {universite}"
        t0 = time.time()
        try:
            satir = tek_universite(tarayici, universite)
            sonuc[universite] = {"durum": "tamam", "satir": satir}
            print(f"{etiket}: TAMAM ({satir} satır, {time.time() - t0:.0f} sn)", flush=True)
        except BosUniversite:
            sonuc[universite] = {"durum": "bos", "neden": "raporda kayıtlı personel yok (TOPLAM = 0)"}
            print(f"{etiket}: BOŞ (portalda kayıtlı personel yok, dosya kaydedilmedi)", flush=True)
        except Exception as hata:  # tek bir üniversite tüm çalışmayı durdurmasın
            sonuc[universite] = {"durum": "hata", "neden": ilk_satir(hata)}
            hatalilar.append(universite)
            print(f"{etiket}: HATA - {ilk_satir(hata)}", flush=True)
        DURUM_YOLU.write_text(json.dumps(
            {"guncelleme": datetime.now().isoformat(timespec="seconds"), "sonuc": sonuc},
            ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(random.uniform(*nazik_bekleme))  # siteye yük bindirmemek için
    return hatalilar


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", action="store_true", help="yalnızca üniversite listesini oku")
    ap.add_argument("--en-fazla", type=int, default=None, help="en fazla N eksik üniversite işle")
    ap.add_argument("--izle", action="store_true", help="tarayıcı penceresini göster")
    ap.add_argument("--liste-yenile", action="store_true", help="kayıtlı listeyi yok sayıp yeniden oku")
    a = ap.parse_args()

    HAM_KLASOR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        tarayici = p.chromium.launch(headless=not a.izle, slow_mo=200)
        try:
            adlar = liste_al(tarayici, a.liste or a.liste_yenile)
            print(f"Üniversite listesi: {len(adlar)} ad  ({LISTE_YOLU})")
            if a.liste:
                print("İlk 5:", adlar[:5])
                print("Son 5:", adlar[-5:])
                return

            bekleyenler = [u for u in adlar if not zaten_gecerli(u)]
            print(f"Zaten geçerli: {len(adlar) - len(bekleyenler)}  |  İndirilecek: {len(bekleyenler)}")
            if a.en_fazla:
                bekleyenler = bekleyenler[: a.en_fazla]
                print(f"--en-fazla {a.en_fazla}: yalnızca ilk {len(bekleyenler)} işlenecek")

            sonuc = {}
            hatalilar = tur_at(tarayici, bekleyenler, sonuc, 1, len(bekleyenler), (2, 4))
            if hatalilar:
                print(f"\n--- 2. tur: {len(hatalilar)} hatalı üniversite yeniden deneniyor ---")
                time.sleep(10)
                hatalilar = tur_at(tarayici, hatalilar, sonuc, 1, len(hatalilar), (4, 7))

            tamam = sum(1 for v in sonuc.values() if v["durum"] == "tamam")
            bos = [u for u, v in sonuc.items() if v["durum"] == "bos"]
            print(f"\nBitti. Bu çalışmada tamam: {tamam}, boş: {len(bos)}, hata: {len(hatalilar)}")
            for u in bos:
                print("  BOŞ:", u)
            for u in hatalilar:
                print("  HATA:", u, "->", sonuc[u]["neden"])
            print("Ayrıntı:", DURUM_YOLU)
        finally:
            tarayici.close()


if __name__ == "__main__":
    main()
