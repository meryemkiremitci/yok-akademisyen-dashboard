"use strict";
/* Akademisyen dashboard ön yüzü.
   Veri: veri.js içindeki window.VERI (scripts/frontend_veri_uret.py üretir).
   Grafikler kütüphanesiz, düz HTML/CSS ile çizilir.
   Dosyanın akışı: yardımcılar -> hesaplama -> ipucu -> 3 çizim fonksiyonu -> filtreler -> başlat. */

const UNVANLAR = ["Profesör", "Doçent", "Doktor Öğretim Üyesi", "Öğretim Görevlisi", "Araştırma Görevlisi"];
const ESIK = 5;     // Bir grupta bundan az kişi varsa dağılım gösterilmez (tek kişi tanımlanabilir).
const TUMU = "Tümü";

// --- Yardımcılar -------------------------------------------------------------
const sayiBicimi = new Intl.NumberFormat("tr-TR");
const yuzdeBicimi = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });
const tamSayi = (n) => sayiBicimi.format(n);
const yuzde = (parca, toplam) => (100 * parca) / toplam;
const yuzdeYazi = (y) => "%" + yuzdeBicimi.format(y);

// Eleman üretir. Metni her zaman textContent ile veriyoruz (innerHTML yok):
// ad gibi veriler sayfaya kod olarak değil, düz yazı olarak girer.
function el(etiket, sinif, metin) {
  const e = document.createElement(etiket);
  if (sinif) e.className = sinif;
  if (metin !== undefined) e.textContent = metin;
  return e;
}
const tr = (a, b) => a.localeCompare(b, "tr");

// Kurum türleri: YÖK'ün yazdığı kod -> kullanıcıya görünen ad.
const TUR_ADLARI = { "DEVLET": "Devlet üniversitesi", "VAKIF": "Vakıf üniversitesi", "VAKIF MYO": "Vakıf meslek yüksekokulu" };
const turAdi = (t) => TUR_ADLARI[t] || t;
const KUCUK_SECIM = 100;   // bundan az kişide yüzde uyarısı gösterilir

// Arama için: küçük harfe çevir ve Türkçe harfleri sadeleştir ("ULUDAĞ" ve "uludag" eşleşsin).
function katla(s) {
  return s.toLocaleLowerCase("tr")
    .replace(/ı/g, "i").replace(/ğ/g, "g").replace(/ü/g, "u")
    .replace(/ş/g, "s").replace(/ö/g, "o").replace(/ç/g, "c")
    .replace(/[âä]/g, "a").replace(/î/g, "i").replace(/û/g, "u");
}

// --- Hesaplama ---------------------------------------------------------------
// Kayıt listesini toplar: { E, K, unvan: { "Profesör": {E, K}, ... } }
function topla(kayitlar) {
  const sonuc = { E: 0, K: 0, unvan: {} };
  for (const u of UNVANLAR) sonuc.unvan[u] = { E: 0, K: 0 };
  for (const k of kayitlar) {
    for (const u of UNVANLAR) {
      const [e, kd] = k.unvan[u];
      sonuc.unvan[u].E += e;
      sonuc.unvan[u].K += kd;
      sonuc.E += e;
      sonuc.K += kd;
    }
  }
  return sonuc;
}

// Kayıtları "fakulte" ya da "bolum" alanına göre gruplar: [{ ad, E, K }]
function grupla(kayitlar, alan) {
  const harita = new Map();
  for (const k of kayitlar) {
    if (!harita.has(k[alan])) harita.set(k[alan], []);
    harita.get(k[alan]).push(k);
  }
  return Array.from(harita, ([ad, liste]) => {
    const t = topla(liste);
    return { ad, E: t.E, K: t.K };
  });
}

// --- İpucu (üzerine gelince / klavye odağında) ---------------------------------
const ipucuKutusu = document.getElementById("ipucu");

function ipucuGizle() { ipucuKutusu.hidden = true; }

// satirlar: [{ renk, ad, deger }]  Değer öne çıkar, ad ikincil renkte.
function ipucuBagla(oge, baslik, satirlar) {
  const goster = (x, y) => {
    ipucuKutusu.replaceChildren(el("div", "ipucu-baslik", baslik));
    for (const s of satirlar) {
      const satir = el("div", "ipucu-satir");
      if (s.renk) {
        const anahtar = el("span", "ipucu-anahtar");
        anahtar.style.background = s.renk;
        satir.appendChild(anahtar);
      }
      satir.appendChild(el("strong", "", s.deger));
      satir.appendChild(el("span", "ikincil", s.ad));
      ipucuKutusu.appendChild(satir);
    }
    ipucuKutusu.hidden = false;
    // Ekranın dışına taşmasın.
    const g = ipucuKutusu.offsetWidth, y2 = ipucuKutusu.offsetHeight;
    ipucuKutusu.style.left = Math.max(8, Math.min(x + 14, window.innerWidth - g - 8)) + "px";
    ipucuKutusu.style.top = Math.max(8, Math.min(y + 14, window.innerHeight - y2 - 8)) + "px";
  };
  oge.tabIndex = 0;
  oge.addEventListener("pointermove", (o) => goster(o.clientX, o.clientY));
  oge.addEventListener("pointerleave", ipucuGizle);
  oge.addEventListener("focus", () => {
    const r = oge.getBoundingClientRect();
    goster(r.left + 12, r.top + r.height / 2);
  });
  oge.addEventListener("blur", ipucuGizle);
}

function cinsiyetSatirlari(kadin, erkek) {
  const toplam = kadin + erkek;
  return [
    { renk: "var(--kadin)", ad: "Kadın", deger: `${tamSayi(kadin)} (${yuzdeYazi(yuzde(kadin, toplam))})` },
    { renk: "var(--erkek)", ad: "Erkek", deger: `${tamSayi(erkek)} (${yuzdeYazi(yuzde(erkek, toplam))})` },
  ];
}

function lejantYap() {
  const kap = el("div", "lejant");
  for (const [sinif, ad] of [["kadin-renk", "Kadın"], ["erkek-renk", "Erkek"]]) {
    const oge = el("span");
    oge.appendChild(el("i", sinif));
    oge.appendChild(document.createTextNode(ad));
    kap.appendChild(oge);
  }
  return kap;
}

// Her grafiğin altındaki "tablo olarak göster" bölümü (ipucuna gerek kalmadan tüm değerler).
function tabloYap(kap, basliklar, satirlar) {
  kap.replaceChildren();
  const tablo = el("table");
  const ust = el("tr");
  basliklar.forEach((b, i) => ust.appendChild(el("th", i > 0 ? "sayi" : "", b)));
  tablo.appendChild(el("thead")).appendChild(ust);
  const govde = el("tbody");
  for (const s of satirlar) {
    const tr_ = el("tr");
    s.forEach((h, i) => tr_.appendChild(el("td", i > 0 ? "sayi" : "", h)));
    govde.appendChild(tr_);
  }
  tablo.appendChild(govde);
  kap.appendChild(tablo);
}

const GIZLI_YAZI = `<${ESIK} kişi`;
function oranYazisi(kadin, erkek) {
  const n = kadin + erkek;
  return n >= ESIK ? yuzdeYazi(yuzde(kadin, n)) : "gizli";
}

// --- 1) Özet: büyük sayı + bölünmüş çubuk --------------------------------------
function ozetCiz(t) {
  const toplam = t.E + t.K;
  const tur = turAdi(VERI.universiteler[durum.universite].tur);
  document.getElementById("ozet-kapsam").textContent =
    durum.fakulte === TUMU ? `${durum.universite} · ${tur}` : `${durum.universite} · ${durum.fakulte}`;
  // Küçük seçimlerde bir kişi yüzdeyi birkaç puan oynatır; kullanıcı bunu bilsin.
  const uyari = document.getElementById("ozet-not");
  uyari.hidden = !(toplam >= ESIK && toplam < KUCUK_SECIM);
  uyari.textContent = `Bu seçimde yalnızca ${tamSayi(toplam)} akademisyen var. Yüzdeler küçük sayılara dayanır: bir kişi oranı birkaç puan değiştirebilir.`;
  const hero = document.getElementById("hero");
  const alt = document.getElementById("ozet-alt");
  const cubuk = document.getElementById("bolunmus");
  const lejant = document.getElementById("ozet-lejant");
  cubuk.replaceChildren();
  lejant.replaceChildren();
  cubuk.removeAttribute("aria-label");

  if (toplam < ESIK) {
    hero.textContent = "—";
    alt.textContent = toplam === 0 ? "Bu seçimde kayıt yok." : `${ESIK}'ten az akademisyen olduğu için dağılım gösterilmiyor.`;
    return;
  }
  const pk = yuzde(t.K, toplam);
  hero.textContent = yuzdeYazi(pk);
  alt.textContent = `Toplam ${tamSayi(toplam)} akademisyen`;

  cubuk.setAttribute("role", "img");
  cubuk.setAttribute("aria-label",
    `Kadın ${tamSayi(t.K)} (${yuzdeYazi(pk)}), erkek ${tamSayi(t.E)} (${yuzdeYazi(100 - pk)})`);
  for (const [sinif, sayi, pay] of [["kadin", t.K, pk], ["erkek", t.E, 100 - pk]]) {
    const blok = el("div", "blok " + sinif);
    blok.style.flex = `${pay} 1 0`;                       // genişlik, payla orantılı
    if (pay >= 12) blok.textContent = tamSayi(sayi);      // sığmıyorsa yazma
    ipucuBagla(blok, `${durum.universite}`, cinsiyetSatirlari(t.K, t.E));
    cubuk.appendChild(blok);
  }
  lejant.appendChild(lejantYap());
}

// --- 2) Unvana göre: her unvan için %100 yığılmış çubuk ---------------------------
function unvanCiz(t) {
  const kap = document.getElementById("unvan-grafik");
  const lejant = document.getElementById("unvan-lejant");
  kap.replaceChildren();
  lejant.replaceChildren(lejantYap());
  const tablo = [];

  for (const u of UNVANLAR) {
    const { E, K } = t.unvan[u];
    const n = E + K;
    const satir = el("div", "u-satir");
    const etiket = el("div", "u-etiket", u);
    etiket.appendChild(el("small", "", `${tamSayi(n)} kişi`));
    satir.appendChild(etiket);

    const cubuk = el("div", "u-cubuk");
    if (n >= ESIK) {
      const pk = yuzde(K, n);
      cubuk.setAttribute("role", "img");
      cubuk.setAttribute("aria-label", `${u}: kadın ${yuzdeYazi(pk)}, erkek ${yuzdeYazi(100 - pk)}`);
      for (const [sinif, pay] of [["kadin", pk], ["erkek", 100 - pk]]) {
        const parca = el("div", "parca " + sinif);
        parca.style.flex = `${pay} 1 0`;
        if (pay >= 14) parca.textContent = yuzdeYazi(pay);
        ipucuBagla(parca, `${u} (${tamSayi(n)} kişi)`, cinsiyetSatirlari(K, E));
        cubuk.appendChild(parca);
      }
    } else {
      cubuk.appendChild(el("span", "bos", n === 0 ? "Kayıt yok" : `${ESIK}'ten az kişi, dağılım gösterilmiyor`));
    }
    satir.appendChild(cubuk);
    kap.appendChild(satir);
    tablo.push(n >= ESIK
      ? [u, tamSayi(K), tamSayi(E), tamSayi(n), yuzdeYazi(yuzde(K, n))]
      : [u, GIZLI_YAZI, GIZLI_YAZI, tamSayi(n), "gizli"]);
  }
  tabloYap(document.getElementById("unvan-tablo"), ["Unvan", "Kadın", "Erkek", "Toplam", "Kadın oranı"], tablo);
}

// --- 3) Fakülte (ya da bölüm) bazında kadın oranı: sıralı yatay çubuklar ----------
function birimCiz(gruplar, genel, baslik, ortalamaAdi, birimAdi) {
  document.getElementById("birim-baslik").textContent = baslik;
  document.getElementById("birim-alt").textContent =
    "Kadın oranı, yüksekten düşüğe sıralı. Kesikli çizgi ortalamayı gösterir.";
  const kap = document.getElementById("birim-grafik");
  kap.replaceChildren();

  const oran = (g) => yuzde(g.K, g.E + g.K);
  const gorunen = gruplar.filter((g) => g.E + g.K >= ESIK).sort((a, b) => oran(b) - oran(a) || tr(a.ad, b.ad));
  const gizli = gruplar.filter((g) => g.E + g.K < ESIK).sort((a, b) => tr(a.ad, b.ad));
  const genelN = genel.E + genel.K;
  const ort = genelN >= ESIK ? yuzde(genel.K, genelN) : null;

  // Üstte ortalamanın adı ve değeri (referans çizgisi "adı ve sayısıyla" biter).
  if (ort !== null) {
    const ust = el("div", "b-satir ref-baslik");
    ust.appendChild(el("div"));
    const alan = el("div", "b-alan");
    const iz = el("div", "iz");
    const e = el("span", "ref-etiket", `${ortalamaAdi} ${yuzdeYazi(ort)}`);
    e.style.left = ort + "%";
    iz.appendChild(e);
    alan.appendChild(iz);
    ust.appendChild(alan);
    kap.appendChild(ust);
  }

  for (const g of gorunen) {
    const n = g.E + g.K;
    const p = oran(g);
    const satir = el("div", "b-satir");
    satir.setAttribute("aria-label", `${g.ad}: kadın oranı ${yuzdeYazi(p)}, ${tamSayi(n)} kişi`);
    const etiket = el("div", "b-etiket", g.ad);
    etiket.appendChild(el("small", "", `${tamSayi(n)} kişi`));
    satir.appendChild(etiket);

    const alan = el("div", "b-alan");
    const iz = el("div", "iz");
    const cubuk = el("div", "cubuk");
    cubuk.style.width = p + "%";
    iz.appendChild(cubuk);
    const deger = el("span", "deger", yuzdeYazi(p));
    deger.style.left = `calc(${p}% + 6px)`;
    iz.appendChild(deger);
    if (ort !== null) {
      const ref = el("div", "ref");
      ref.style.left = ort + "%";
      iz.appendChild(ref);
    }
    alan.appendChild(iz);
    satir.appendChild(alan);
    ipucuBagla(satir, `${g.ad} (${tamSayi(n)} kişi)`, cinsiyetSatirlari(g.K, g.E));   // tüm satır tıklama alanı
    kap.appendChild(satir);
  }

  // Alt eksen: 0 / %50 / %100
  const eksen = el("div", "b-satir eksen");
  eksen.appendChild(el("div"));
  const eksenAlan = el("div", "b-alan");
  const eksenIz = el("div", "iz");
  for (const [konum, yazi, kayma] of [[0, "%0", "0"], [50, "%50", "-50%"], [100, "%100", "-100%"]]) {
    const tik = el("span", "tik", yazi);
    tik.style.left = konum + "%";
    tik.style.transform = `translateX(${kayma})`;
    eksenIz.appendChild(tik);
  }
  eksenAlan.appendChild(eksenIz);
  eksen.appendChild(eksenAlan);
  kap.appendChild(eksen);

  const gizliYazi = document.getElementById("birim-gizli");
  gizliYazi.textContent = gizli.length
    ? `Gösterilmeyen birimler (${ESIK}'ten az akademisyen): ${gizli.map((g) => g.ad).join(", ")}`
    : "";

  const tablo = gorunen.map((g) => [g.ad, tamSayi(g.K), tamSayi(g.E), tamSayi(g.E + g.K), yuzdeYazi(oran(g))])
    .concat(gizli.map((g) => [g.ad, GIZLI_YAZI, GIZLI_YAZI, tamSayi(g.E + g.K), "gizli"]));
  tabloYap(document.getElementById("birim-tablo"), [birimAdi, "Kadın", "Erkek", "Toplam", "Kadın oranı"], tablo);
}

// --- Filtreler ve başlatma -----------------------------------------------------
const durum = { universite: null, fakulte: TUMU };

function secilenKayitlar() {
  const u = VERI.universiteler[durum.universite];
  return durum.fakulte === TUMU ? u.kayitlar : u.kayitlar.filter((k) => k.fakulte === durum.fakulte);
}

function ciz() {
  ipucuGizle();
  const kayitlar = secilenKayitlar();
  const t = topla(kayitlar);
  ozetCiz(t);
  unvanCiz(t);
  if (durum.fakulte === TUMU) {
    birimCiz(grupla(kayitlar, "fakulte"), t, "Fakülte ve yüksekokullara göre kadın oranı", "Üniversite ortalaması", "Fakülte / birim");
  } else {
    birimCiz(grupla(kayitlar, "bolum"), t, `${durum.fakulte}: bölümlere göre kadın oranı`, "Fakülte ortalaması", "Bölüm");
  }
}

function fakulteSecenekleriniDoldur() {
  const sel = document.getElementById("fakulte");
  const adlar = [...new Set(VERI.universiteler[durum.universite].kayitlar.map((k) => k.fakulte))].sort(tr);
  sel.replaceChildren(new Option(TUMU, TUMU));
  for (const ad of adlar) sel.appendChild(new Option(ad, ad));
  sel.value = durum.fakulte;
}

// Kısaltma: kelimelerin baş harfleri. "ORTA DOĞU TEKNİK ÜNİVERSİTESİ" -> "odtu", "İSTANBUL TEKNİK ÜNİVERSİTESİ" -> "itu".
function kisaltma(ad) {
  return katla(ad).split(/\s+/).filter(Boolean).map((k) => k[0]).join("");
}

// Tür ve arama kutusuna göre üniversite listesini yeniden kurar.
// Dönüş: eşleşme var mı. Seçili üniversite listede kalmıyorsa ilk eşleşmeye geçer ve yeniden çizer.
function universiteSecenekleriniDoldur() {
  const sel = document.getElementById("universite");
  const sonuc = document.getElementById("ara-sonuc");
  const aranan = katla(document.getElementById("ara").value.trim());
  const tur = document.getElementById("tur").value;
  const adlar = Object.keys(VERI.universiteler).sort(tr).filter((ad) =>
    (tur === TUMU || VERI.universiteler[ad].tur === tur) && (katla(ad).includes(aranan) || (aranan.length >= 2 && kisaltma(ad).includes(aranan))));

  sel.replaceChildren();
  if (adlar.length === 0) {
    sel.appendChild(new Option("Eşleşen kurum yok", ""));
    sel.disabled = true;
    sonuc.textContent = "0 eşleşme";
    return false;
  }
  sel.disabled = false;
  for (const ad of adlar) {
    const etiket = VERI.universiteler[ad].tur === "VAKIF MYO" ? `${ad} (MYO)` : ad;
    sel.appendChild(new Option(etiket, ad));
  }
  sonuc.textContent = `${adlar.length} kurum`;
  if (adlar.includes(durum.universite)) {
    sel.value = durum.universite;
  } else {
    durum.universite = adlar[0];
    sel.value = adlar[0];
    durum.fakulte = TUMU;
    fakulteSecenekleriniDoldur();
    ciz();
  }
  return true;
}

function baslat() {
  // Tür seçenekleri verideki türlerden kurulur; sıra: devlet, vakıf, MYO.
  const turSel = document.getElementById("tur");
  const turler = new Set(Object.values(VERI.universiteler).map((u) => u.tur));
  turSel.appendChild(new Option("Tümü", TUMU));
  for (const t of Object.keys(TUR_ADLARI)) if (turler.has(t)) turSel.appendChild(new Option(turAdi(t), t));

  universiteSecenekleriniDoldur();   // ilk çizim burada yapılır

  turSel.addEventListener("change", universiteSecenekleriniDoldur);
  document.getElementById("ara").addEventListener("input", universiteSecenekleriniDoldur);
  document.getElementById("universite").addEventListener("change", (o) => {
    durum.universite = o.target.value;
    durum.fakulte = TUMU;             // üniversite değişince fakülte filtresi sıfırlanır
    fakulteSecenekleriniDoldur();
    ciz();
  });
  document.getElementById("fakulte").addEventListener("change", (o) => {
    durum.fakulte = o.target.value;
    ciz();
  });

  const adSayisi = Object.keys(VERI.universiteler).length;
  if (adSayisi < 10) {
    const not = document.getElementById("durum-notu");
    not.hidden = false;
    not.textContent = `Veri toplama sürüyor: şu an ${adSayisi} üniversite yüklü.`;
  }
  document.getElementById("kaynak-notu").textContent =
    `Kaynak: ${VERI.kaynak}, ${VERI.tarih} tarihli kayıtlar. Veriler üniversitelerin YÖKSİS kayıtlarına dayanır; ` +
    `üniversitelerin kendi kayıtlarından küçük farklar olabilir. ${ESIK}'ten az kişi içeren gruplarda dağılım gösterilmez.`;
}

baslat();
