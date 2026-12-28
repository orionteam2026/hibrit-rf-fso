import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import pandas as pd

from src.ayarlar import ayar_oku, kopyala, SONUC_KLASORU
from src.senaryo import cok_tohumlu
from src.sistem import HatTablosu, senaryo
from deneyler.S1_hat_tablosu import HAVA, SALDIRI, OLCUTLER, GENIS_ESIK

CIKTI = SONUC_KLASORU / "S4"
YENI_TOHUMLAR = [5, 6, 7]
OLCULER = ["B_teslim_orani", "A_acikta_orani", "A_ort_gecikme_dk", "A_maks_gecikme_dk",
           "AoI_fark_ort_s", "Eb_pJ"]


def tablo_uret(tohumlar, **kanal_arg):
    ayar0 = ayar_oku()
    surekli = kopyala(ayar0)
    surekli["karistirma"]["baslama_olasiligi"] = 1.0
    surekli["karistirma"]["devam_olasiligi"] = 1.0
    parcalar = []
    for ad, jnr in SALDIRI:
        for h in HAVA:
            a = ayar0 if jnr is None else surekli
            df = cok_tohumlu(a, hava=h, karistirma=jnr is not None, JNR_dB=jnr,
                             tohumlar=tohumlar, ek_sutunlar={"saldiri": ad}, **kanal_arg)
            parcalar.append(df)
            dg = cok_tohumlu(a, hava=h, karistirma=jnr is not None, JNR_dB=jnr,
                             tohumlar=tohumlar, ek_sutunlar={"saldiri": ad},
                             esikler=GENIS_ESIK, kurallar=["cift_esik_kf_mrc"], **kanal_arg)
            dg["kural"] = "cift_esik_kf_mrc_genis"
            parcalar.append(dg)
    ham = pd.concat(parcalar, ignore_index=True)
    return ham.groupby(["saldiri", "hava", "kural"])[OLCUTLER].mean().reset_index()


_TAB = {}


def _is(arg):
    ad, t = arg
    ayar = ayar_oku()
    satirlar = senaryo(ayar, _TAB[ad], t)
    for r in satirlar:
        r["tablo"] = ad
    return satirlar


def _baslat(tablolar):
    _TAB.update({ad: HatTablosu(df) for ad, df in tablolar.items()})


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    eski = pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv")
    yeni = tablo_uret(YENI_TOHUMLAR)
    yeni.to_csv(CIKTI / "S4_hat_tablosu_seed5-7.csv", index=False, encoding="utf-8-sig")
    print("yeni hat tablosu (seed 5-7) hazir", flush=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    isler = [(ad, t) for ad in ("seed2-4", "seed5-7") for t in tohumlar]
    with Pool(initializer=_baslat, initargs=({"seed2-4": eski, "seed5-7": yeni},)) as havuz:
        sonuc = [r for parca in havuz.map(_is, isler) for r in parca]
    d = pd.DataFrame(sonuc)
    d.to_csv(CIKTI / "S4_ham.csv", index=False, encoding="utf-8-sig")
    o = d.groupby(["politika", "tablo"])[OLCULER].mean().unstack("tablo")
    satir = []
    for p in o.index:
        for m in OLCULER:
            a, b = o.loc[p, (m, "seed2-4")], o.loc[p, (m, "seed5-7")]
            satir.append(dict(politika=p, olcut=m, tablo_seed2_4=a, tablo_seed5_7=b,
                              fark=b - a, goreli_fark=(b - a) / a if a else float("nan")))
    oz = pd.DataFrame(satir)
    oz.to_csv(CIKTI / "S4_tablo_duyarliligi.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 200)
    print(oz.round(5).to_string(index=False))


if __name__ == "__main__":
    main()
