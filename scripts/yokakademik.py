"""YÖK Akademik (akademik.yok.gov.tr) için yardımcılar: birim kodları ve arama linki üretimi.

Site herkese açık bir arama sayfası sunuyor. Filtreler adresin içinde JSON olarak taşınıyor ve
birimler "şifreli" kodlarla (örn. mungc_wImXp8o3V7sK5pHQ) tanımlanıyor. Kodları üreten servis:

  /api/genel/birim-list?listVal=1                  -> üniversiteler (209 kayıt)
  /api/genel/birim-list?listVal=2&q=<üniv kodu>    -> o üniversitenin fakülte/birimleri
  /api/genel/birim-list?listVal=3&q=<fakülte kodu> -> o fakültenin bölümleri

Kullanım:
  python scripts/yokakademik.py        # üniversite kodlarını kaydet, adlarımızla eşleştir, raporla
"""
import json
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote, quote_plus
from urllib.request import Request, urlopen

BASE = "https://akademik.yok.gov.tr"
PROJE = Path(__file__).parent.parent
CIKTI = PROJE / "data" / "processed" / "yokakademik_universiteler.json"
BIZIM_LISTE = PROJE / "data" / "raw" / "_universite_listesi.json"


def _istek(yol):
    """Servisi düz HTTP ile çağırır. Dönüş: ayrıştırılmış JSON."""
    r = Request(BASE + yol, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urlopen(r, timeout=30) as yanit:
        return json.loads(yanit.read().decode("utf-8"))


def _tarayici_ile(yol):
    """Düz istek reddedilirse: sayfayı gerçek tarayıcıda açıp isteği oradan yap."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        tarayici = p.chromium.launch(headless=True)
        sayfa = tarayici.new_page()
        sayfa.goto(BASE + "/")
        sonuc = sayfa.evaluate("async (y) => (await fetch(y)).json()", yol)
        tarayici.close()
        return sonuc


def birim_listesi(liste_no, q=None):
    """birim-list servisinden [(ad, kod), ...] döndürür."""
    yol = f"/api/genel/birim-list?listVal={liste_no}" + (f"&q={quote(q, safe='')}" if q else "")
    try:
        yanit = _istek(yol)
    except (URLError, OSError, ValueError) as hata:
        print(f"Düz istek olmadı ({hata}); tarayıcı ile deneniyor...", file=sys.stderr)
        yanit = _tarayici_ile(yol)
    kayitlar = yanit["data"] if isinstance(yanit, dict) else yanit
    return [(k["label"], k["value"]) for k in kayitlar]


def arama_linki(univ, fakulte=None, bolum=None):
    """Akademisyen arama sayfasının linkini üretir.

    Her argüman (ad, kod) ikilisidir. Fakülte ve bölüm verilmezse yalnızca üniversiteye göre süzer.
    Bölüm verilip fakülte verilmezse bölüm yok sayılır: site hiyerarşiyi fakülte üzerinden kurar.
    """
    def parca(ad_kod):
        ad, kod = ad_kod
        return {"value": kod, "matchMode": "equals", "displayValue": ad}

    filtreler = {"univId": parca(univ)}
    if fakulte:
        filtreler["facultyId"] = parca(fakulte)
        if bolum:
            filtreler["departmentId"] = parca(bolum)
    ham = json.dumps(filtreler, ensure_ascii=False, separators=(",", ":"))
    return f"{BASE}/search-results?category=academics&filters={quote_plus(ham)}"


def main():
    universiteler = birim_listesi(1)
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(json.dumps(dict(universiteler), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"YÖK Akademik: {len(universiteler)} kurum, kaydedildi: {CIKTI}")

    if not BIZIM_LISTE.exists():
        print("Bizim liste yok, eşleştirme atlandı.")
        return
    bizim = json.loads(BIZIM_LISTE.read_text(encoding="utf-8"))
    kodlu = dict(universiteler)
    eslesmeyen = [ad for ad in bizim if ad not in kodlu]
    print(f"Bizim {len(bizim)} adın {len(bizim) - len(eslesmeyen)} tanesi birebir eşleşti.")
    if eslesmeyen:
        print("Bizde olup YÖK Akademik'te aynı yazılmayanlar:")
        for ad in eslesmeyen:
            print("  -", ad)
    sadece_onlarda = [ad for ad in kodlu if ad not in set(bizim)]
    if sadece_onlarda:
        print("YÖK Akademik'te olup bizde olmayanlar:")
        for ad in sadece_onlarda:
            print("  -", ad)


if __name__ == "__main__":
    main()
