import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import numpy as np
import pandas as pd
from scipy.stats import t as t_dag

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.sistem import HatTablosu, senaryo
from deneyler.S4_tablo_duyarliligi import tablo_uret

CIKTI = SONUC_KLASORU / "S8"
GECIKME_ADIM = [1, 5]
OLC = ["A_acikta_orani", "A_ort_gecikme_dk", "A_maks_gecikme_dk", "AoI_fark_ort_s", "B_teslim_orani",
       "ort_kesinti", "A_zorunlu_orani", "Eb_pJ"]
_TAB = {}


def _baslat(tablolar):
    _TAB.update({ad: HatTablosu(df) for ad, df in tablolar.items()})


def _is(arg):
    ad, t = arg
    satirlar = senaryo(ayar_oku(), _TAB[ad], t)
    for r in satirlar:
        r["olcum_gecikmesi_ms"] = ad
    return satirlar


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    adim_ms = ayar["zaman"]["adim_ms"]
    tablolar = {0.0: pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv")}
    for g in GECIKME_ADIM:
        ms = round(g * adim_ms, 6)
        tab = tablo_uret([2, 3, 4], gecikme=g)
        tab.to_csv(CIKTI / f"S8_hat_tablosu_gecikme{ms:g}ms.csv", index=False, encoding="utf-8-sig")
        tablolar[ms] = tab
        print(f"  {ms:g} ms gecikmeli hat tablosu hazir", flush=True)
    tohumlar = ayar["sistem"]["tohumlar"]
    isler = [(ad, t) for ad in tablolar for t in tohumlar]
    with Pool(2, initializer=_baslat, initargs=(tablolar,)) as havuz:
        sonuc = [r for p in havuz.map(_is, isler) for r in p]
    d = pd.DataFrame(sonuc)
    d.to_csv(CIKTI / "S8_ham.csv", index=False, encoding="utf-8-sig")
    g = d.groupby(["olcum_gecikmesi_ms", "politika"], sort=False)[OLC]
    o = g.mean()
    yari = g.std(ddof=1) * t_dag.ppf(0.975, len(tohumlar) - 1) / np.sqrt(len(tohumlar))
    for c in OLC:
        o[c + "_gA95"] = yari[c]
    o = o.reset_index()
    o.to_csv(CIKTI / "S8_ozet.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    print(o.pivot(index="politika", columns="olcum_gecikmesi_ms", values="A_acikta_orani").round(4).to_string())
    print(o.pivot(index="politika", columns="olcum_gecikmesi_ms", values="ort_kesinti").round(4).to_string())


if __name__ == "__main__":
    main()
