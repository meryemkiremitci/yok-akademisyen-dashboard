"""Ham Excel dosyalarını okuyup frontend/veri.js dosyasını üretir.

Geçici ve basit bir sürüm: ön yüzün ihtiyacı olan şeyi üretir
(üniversite > fakülte > bölüm, unvan başına erkek/kadın sayısı).
İleride yerini tam temizleme betiği alacak.
"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJE = Path(__file__).parent.parent
HAM_KLASOR = PROJE / "data" / "raw"
CIKTI = PROJE / "frontend" / "veri.js"

UNVANLAR = ["Profesör", "Doçent", "Doktor Öğretim Üyesi", "Öğretim Görevlisi", "Araştırma Görevlisi"]
BELIRTILMEMIS = "(Belirtilmemiş)"
# Enstitü, bazı yüksekokul vb. bölümlere ayrılmayan birimlerde Bölüm Adı boş geliyor.
BOLUMSUZ = "(Doğrudan birime bağlı)"


def excel_oku(yol):
    """Bir Excel'i okur. Dönüş: (kimlik + sayı sütunları tablosu, sayı sütunlarının adları)."""
    tablo = pd.read_excel(yol, header=None, engine="calamine")
    veri = tablo.iloc[2:]                 # 2 başlık satırını at
    veri = veri[veri[0] != "TOPLAM"]      # son TOPLAM satırını at

    kimlik = veri.iloc[:, :5].copy()
    kimlik.columns = ["universite", "tur", "fakulte", "bolum", "anabilim_dali"]
    # Bölümü olmayan birimler boş geliyor; gruplamada kaybolmasınlar diye etiketliyoruz.
    kimlik["fakulte"] = kimlik["fakulte"].fillna(BELIRTILMEMIS)
    kimlik["bolum"] = kimlik["bolum"].fillna(BOLUMSUZ)
    # Tür sütununda fazladan boşluk var ("VAKIF   MYO"); tek boşluğa indiriyoruz.
    kimlik["tur"] = kimlik["tur"].astype(str).str.split().str.join(" ")

    # Excel'de sayılar metin; sayıya çeviriyoruz. 18 sütun = 6 grup x (E, K, T).
    sayilar = veri.iloc[:, 5:23].apply(pd.to_numeric)
    sutunlar = []
    for i, unvan in enumerate(UNVANLAR):
        kimlik[unvan + "|E"] = sayilar.iloc[:, 3 * i]      # erkek
        kimlik[unvan + "|K"] = sayilar.iloc[:, 3 * i + 1]  # kadın (T'yi atıyoruz: T = E + K)
        sutunlar += [unvan + "|E", unvan + "|K"]
    return kimlik, sutunlar


def universiteleri_uret(dosyalar):
    sonuc = {}
    for yol in dosyalar:
        kimlik, sutunlar = excel_oku(yol)
        for (universite, tur), parca in kimlik.groupby(["universite", "tur"]):
            # Anabilim dalı düzeyini bölüm düzeyinde topluyoruz (küçük sayılar kişiyi tanımlayabilir).
            birimler = parca.groupby(["fakulte", "bolum"], as_index=False)[sutunlar].sum()
            kayitlar = []
            for _, s in birimler.iterrows():
                kayitlar.append({
                    "fakulte": s["fakulte"],
                    "bolum": s["bolum"],
                    "unvan": {u: [int(s[u + "|E"]), int(s[u + "|K"])] for u in UNVANLAR},
                })
            sonuc[universite] = {"tur": tur, "kayitlar": kayitlar}
    return sonuc


def main():
    dosyalar = sorted(p for p in HAM_KLASOR.glob("*.xls") if not p.name.startswith("_"))
    if not dosyalar:
        raise SystemExit(f"{HAM_KLASOR} içinde .xls dosyası yok.")

    universiteler = universiteleri_uret(dosyalar)
    tarih = datetime.fromtimestamp(max(p.stat().st_mtime for p in dosyalar)).strftime("%d.%m.%Y")

    veri = {
        "kaynak": "YÖK İstatistik Portalı (istatistik.yok.gov.tr)",
        "tarih": tarih,
        "universiteler": universiteler,
    }
    CIKTI.write_text(
        "// scripts/frontend_veri_uret.py tarafından üretildi, elle değiştirmeyin.\n"
        "window.VERI = " + json.dumps(veri, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    toplam_e = toplam_k = 0
    turler = {}
    for ad, u in universiteler.items():
        toplam_e += sum(k["unvan"][x][0] for k in u["kayitlar"] for x in UNVANLAR)
        toplam_k += sum(k["unvan"][x][1] for k in u["kayitlar"] for x in UNVANLAR)
        turler[u["tur"]] = turler.get(u["tur"], 0) + 1
    print(f"{len(universiteler)} kurum, toplam {toplam_e + toplam_k} (kadın {toplam_k}, erkek {toplam_e})")
    print("Türler:", turler)
    print("Yazıldı:", CIKTI, f"({CIKTI.stat().st_size} bayt)")


if __name__ == "__main__":
    main()
