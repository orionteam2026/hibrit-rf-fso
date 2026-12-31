import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import numpy as np
import pandas as pd

from src import olcutler
from src.ayarlar import ayar_oku, kopyala, db2lin, SONUC_KLASORU
from src.kanal import Kanal
from src.kurallar import tum_kurallar
from src.saldiri import karistirma_uygula
from src.senaryo import esikleri_oku
from src.sistem import HatTablosu, senaryo
from deneyler.S1_hat_tablosu import HAVA, SALDIRI, OLCUTLER
from deneyler.S9_katman_katkisi import esli_test, ozet

CIKTI = SONUC_KLASORU / "S11"
HAT_SEEDLERI = [2, 3, 4]
GECIKMELER = [0, 3]                               # 0 ve 0,3 ms
# Dinleyicinin temel duruma göre sinyal çarpanı: (optik, RF)
DINLEYICI = {
    "Temel (10 dB)": (1.0, 1.0),
    "Optik hatta 20 dB zayıf": (0.1, 1.0),
    "Optik hat dinlenemez": (0.0, 1.0),
    "Güçlü (5 dB)": (float(db2lin(5)), float(db2lin(5))),
}
# Ad, politika, lazer hizalıyken kullanılan hat kuralı, güvenli an yokken bütün gönderim durur mu
YONTEMLER = [
    ("Çift eşik + öncelik", "cift_esik_oncelikli", "cift_esik", False),
    ("Gizliliğe göre seçim + öncelik", "cift_esik_oncelikli", "gizlilik", False),
    ("Gizliliğe göre seçim + durdurma", "cift_esik_oncelikli", "gizlilik", True),
    ("Önerilen", "onerilen", "cift_esik_kf_mrc", False),
    ("Önerilen, gizliliğe göre hat seçimi", "onerilen", "gizlilik", False),
]
OLC = ["A_acikta_orani", "A_maks_gecikme_dk", "A_ort_gecikme_dk", "AoI_fark_ort_s", "B_teslim_orani",
       "A_teslim_orani"]
_TAB = {}


def gizlilik_secimi(kanal, jam, eps):
    """Gizlilik kapasitesi büyük olan hattı seçer (Hassan vd., 2025; Wang vd., 2019).

    Dinleyicinin anlık sinyali bilinemediği için sinyalinin 1 - eps niceliği kullanılır.
    Saldırı alarmı varken RF hattı seçilmez.
    """
    qF, qR, _ = olcutler._dinleyici_nicelikleri(kanal, eps, True)
    cF = np.maximum(0.0, np.log2(1 + kanal.gF_kb) - np.log2(1 + qF))
    cR = np.maximum(0.0, np.log2(1 + jam["gR_kb_jam"]) - np.log2(1 + qR))
    cR = np.where(jam["bayrak"], -1.0, cR)
    esit = cF == cR
    s = (cR > cF).astype(np.int8)
    s[esit & (jam["gR_kb_jam"] > kanal.gF_kb)] = 1
    return s


def _hat(arg):
    dinleyici, gecikme, ad, jnr, h, tohum = arg
    ayar = kopyala(ayar_oku())
    if jnr is not None:
        ayar["karistirma"]["baslama_olasiligi"] = 1.0
        ayar["karistirma"]["devam_olasiligi"] = 1.0
    es = esikleri_oku(ayar)
    k = Kanal(ayar, hava=h, tohum=tohum, gecikme=gecikme)
    cF, cR = DINLEYICI[dinleyici]
    k.eF, k.eR = k.eF * cF, k.eR * cR
    jam = karistirma_uygula(k, ayar, JNR_dB=jnr, tohum=10_000 + tohum, aktif=jnr is not None)
    durum = tum_kurallar(k.gF_kb, jam["gR_kb_jam"], jam["bayrak"], es["tek_dB"], es["alt_dB"], es["ust_dB"],
                         ayar["esikler"]["kesinti_dB"])
    durum["gizlilik"] = gizlilik_secimi(k, jam, ayar["dinleme"]["gizlilik_payi_eps"])
    return [dict(dinleyici=dinleyici, gecikme_ms=gecikme / 10, saldiri=ad, hava=h, kural=kural, tohum=tohum,
                 **olcutler.olc(durum[kural], k, jam, ayar))
            for kural in ("sadece_rf", "sadece_fso", "cift_esik", "cift_esik_kf_mrc", "gizlilik")]


def _duran(t):
    """Güvenli an yokken bütün verinin gönderimi durduğunda hattın tablosu."""
    t = t.copy()
    e = np.where(t.saldiri == "yok", "algyok", "alg")
    oran = np.where(e == "alg", t["K_oran_e0.01_alg"], t["K_oran_e0.01_algyok"])
    risk = np.where(e == "alg", t["K_risk_e0.01_alg"], t["K_risk_e0.01_algyok"])
    t["veri_hizi_Mbps"] = np.where(e == "alg", t["K_hiz_Mbps_e0.01_alg"], t["K_hiz_Mbps_e0.01_algyok"])
    t["OP"] = 1.0 - oran
    t["SinifA_guvenli_Rs1.587"] = oran * (1.0 - risk)
    return t


def _tablo(dinleyici, gecikme_ms, kural, durdurma):
    a = (dinleyici, gecikme_ms, kural, durdurma)
    if a not in _TAB:
        t = pd.read_csv(CIKTI / "S11_hat_tablosu.csv")
        t = t[(t.dinleyici == dinleyici) & (t.gecikme_ms == gecikme_ms)].drop(columns=["dinleyici", "gecikme_ms"])
        if kural == "gizlilik":
            # Politikanın kullandığı hat kuralının yerine gizliliğe göre seçim konur
            t = t[~t.kural.isin(["cift_esik"])]
            t = pd.concat([t, t[t.kural == "gizlilik"].assign(kural="cift_esik")], ignore_index=True)
        if durdurma:
            t = _duran(t)
        _TAB[a] = HatTablosu(t)
    return _TAB[a]


def _sistem(arg):
    (ad, pol, kural, durdurma), dinleyici, gecikme_ms, yuk, t = arg
    tab = _tablo(dinleyici, gecikme_ms, kural, durdurma)
    r = senaryo(ayar_oku(), tab, t, politikalar=[pol], onerilen_kurali=kural, buyuk_TB_gun=yuk)[0]
    r.update(yontem=ad, dinleyici=dinleyici, gecikme_ms=gecikme_ms, buyuk_TB_gun=yuk)
    return r


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    with Pool(2) as havuz:
        isler = [(d, g, ad, jnr, h, t) for d in DINLEYICI for g in GECIKMELER for ad, jnr in SALDIRI
                 if ad != "JNR20" for h in HAVA for t in HAT_SEEDLERI]
        ham = pd.DataFrame([r for p in havuz.map(_hat, isler, chunksize=4) for r in p])
        tab = ham.groupby(["dinleyici", "gecikme_ms", "saldiri", "hava", "kural"])[OLCUTLER].mean().reset_index()
        tab.to_csv(CIKTI / "S11_hat_tablosu.csv", index=False, encoding="utf-8-sig")
        print("hat tablosu tamam", flush=True)
        isler = [(y, d, g / 10, 1.0, t) for d in DINLEYICI for g in GECIKMELER for y in YONTEMLER for t in tohumlar]
        isler += [(y, "Temel (10 dB)", 0.3, 4.8, t) for y in YONTEMLER for t in tohumlar]
        d = pd.DataFrame(havuz.map(_sistem, isler, chunksize=20))
    d.to_csv(CIKTI / "S11_ham.csv", index=False, encoding="utf-8-sig")
    grup = ["dinleyici", "gecikme_ms", "buyuk_TB_gun", "yontem"]
    o = ozet(d, grup, OLC)
    m = d.groupby(grup, sort=False)[["A_acikta_orani", "A_maks_gecikme_dk"]]
    for ad, x in (("medyan", m.median()), ("en_az", m.min()), ("en_cok", m.max())):
        o = o.merge(x.add_suffix("_" + ad).reset_index(), on=grup)
    o.to_csv(CIKTI / "S11_ozet.csv", index=False, encoding="utf-8-sig")
    satir = []
    for (dn, g, y), x in d.groupby(["dinleyici", "gecikme_ms", "buyuk_TB_gun"], sort=False):
        p = x.pivot(index="tohum", columns="yontem", values="A_acikta_orani")
        for a, b in [("Önerilen", "Gizliliğe göre seçim + öncelik"),
                     ("Önerilen", "Gizliliğe göre seçim + durdurma"),
                     ("Önerilen, gizliliğe göre hat seçimi", "Önerilen")]:
            satir.append(dict(dinleyici=dn, gecikme_ms=g, buyuk_TB_gun=y, a=a, b=b, **esli_test(p[a], p[b])))
    s = pd.DataFrame(satir)
    s.to_csv(CIKTI / "S11_testler.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 40)
    print(o[grup + OLC].round(5).to_string(index=False))
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
