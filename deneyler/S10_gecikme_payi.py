import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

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

CIKTI = SONUC_KLASORU / "S10"
GECIKME_ADIM = 3                                  # 0,3 ms: HAPS-yer arası gidiş dönüş
HAT_SEEDLERI = [2, 3, 4]
SECIM_HAT_SEEDLERI = [5, 6, 7]                    # güvenlik payı ayrı seed'lerle seçilir
SECIM_SISTEM_SEEDLERI = list(range(22, 42))
PAYLAR_DB = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]    # gizlilik eşiğine eklenen güvenlik payı
KURALLAR = ["sadece_rf", "sadece_fso", "cift_esik", "cift_esik_kf_mrc"]
YAPILAR = [
    ("Çift eşik + öncelik", "cift_esik_oncelikli", "cift_esik"),
    ("Yalnız Katman 3", "onerilen_tahminsiz", "cift_esik"),
    ("Önerilen", "onerilen", "cift_esik_kf_mrc"),
]
_esas_esik = olcutler.gizlilik_esigi
_TAB = {}


def _hat(arg):
    """Bir koşul ve bir seed için bütün güvenlik paylarının hat düzeyi sonuçları."""
    ad, jnr, h, tohum, gecikme = arg
    ayar = kopyala(ayar_oku())
    if jnr is not None:
        ayar["karistirma"]["baslama_olasiligi"] = 1.0
        ayar["karistirma"]["devam_olasiligi"] = 1.0
    es = esikleri_oku(ayar)
    k = Kanal(ayar, hava=h, tohum=tohum, gecikme=gecikme)
    jam = karistirma_uygula(k, ayar, JNR_dB=jnr, tohum=10_000 + tohum, aktif=jnr is not None)
    durum = tum_kurallar(k.gF_kb, jam["gR_kb_jam"], jam["bayrak"], es["tek_dB"], es["alt_dB"], es["ust_dB"],
                         ayar["esikler"]["kesinti_dB"])
    satir = []
    for pay in PAYLAR_DB:
        olcutler.gizlilik_esigi = lambda q, Rs, c=db2lin(pay): _esas_esik(q, Rs) * c
        for kural in KURALLAR:
            satir.append(dict(saldiri=ad, hava=h, kural=kural, tohum=tohum, pay_dB=pay,
                              **olcutler.olc(durum[kural], k, jam, ayar)))
    olcutler.gizlilik_esigi = _esas_esik
    return satir


def tablolar(havuz, tohumlar, gecikme):
    isler = [(ad, jnr, h, t, gecikme) for ad, jnr in SALDIRI if ad != "JNR20" for h in HAVA for t in tohumlar]
    ham = pd.DataFrame([r for p in havuz.map(_hat, isler) for r in p])
    return ham.groupby(["pay_dB", "saldiri", "hava", "kural"])[OLCUTLER].mean().reset_index()


def tablo_yaz(tab, ad):
    for pay, x in tab.groupby("pay_dB"):
        x.drop(columns="pay_dB").to_csv(CIKTI / f"S10_hat_tablosu_{ad}_pay{pay}dB.csv", index=False,
                                        encoding="utf-8-sig")


def _sistem(arg):
    tablo_adi, (ad, pol, kural), pay, t = arg
    k = (tablo_adi, pay)
    if k not in _TAB:
        _TAB[k] = HatTablosu(pd.read_csv(CIKTI / f"S10_hat_tablosu_{tablo_adi}_pay{pay}dB.csv"))
    r = senaryo(ayar_oku(), _TAB[k], t, politikalar=[pol], onerilen_kurali=kural)[0]
    r.update(yapi=ad, pay_dB=pay)
    return r


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    onerilen = YAPILAR[-1]
    with Pool(2) as havuz:
        # 1) Güvensiz payı en düşük yapan güvenlik payı ayrı seed'lerle seçilir
        tablo_yaz(tablolar(havuz, SECIM_HAT_SEEDLERI, GECIKME_ADIM), "secim")
        s = pd.DataFrame(havuz.map(_sistem, [("secim", onerilen, pay, t) for pay in PAYLAR_DB
                                             for t in SECIM_SISTEM_SEEDLERI]))
        r = s.groupby("pay_dB").A_acikta_orani.mean()
        secilen = int(r.idxmin())
        r.to_csv(CIKTI / "S10_pay_secimi.csv", encoding="utf-8-sig")
        print(r.round(5).to_string(), "\nsecilen pay (dB):", secilen, flush=True)
        # 2) Sonuçlar ana seed'lerle üretilir
        tablo_yaz(tablolar(havuz, HAT_SEEDLERI, GECIKME_ADIM), "sonuc")
        isler = [("sonuc", y, pay, t) for y in YAPILAR for pay in PAYLAR_DB
                 if pay == 0 or y[1] != "cift_esik_oncelikli" for t in tohumlar]
        d = pd.DataFrame(havuz.map(_sistem, isler))
    d.to_csv(CIKTI / "S10_ham.csv", index=False, encoding="utf-8-sig")
    o = ozet(d, ["yapi", "pay_dB"])
    o["secilen"] = o.pay_dB == secilen
    o.to_csv(CIKTI / "S10_ozet.csv", index=False, encoding="utf-8-sig")
    p = d.pivot(index="tohum", columns=["yapi", "pay_dB"], values="A_acikta_orani")
    satir = [dict(a=f"{a[0]} {a[1]} dB", b=f"{b[0]} {b[1]} dB", **esli_test(p[a], p[b])) for a, b in [
        (("Önerilen", 0), ("Çift eşik + öncelik", 0)), (("Önerilen", secilen), ("Çift eşik + öncelik", 0)),
        (("Önerilen", secilen), ("Önerilen", 0))]]
    q = pd.DataFrame(satir)
    q.to_csv(CIKTI / "S10_testler.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(o.round(5).to_string(index=False))
    print(q.to_string(index=False))


if __name__ == "__main__":
    main()
