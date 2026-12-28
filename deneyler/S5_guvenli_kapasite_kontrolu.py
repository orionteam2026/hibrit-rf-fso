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

CIKTI = SONUC_KLASORU / "S5"
OLC = ["A_acikta_orani", "A_ort_gecikme_dk", "A_maks_gecikme_dk", "AoI_fark_ort_s", "B_teslim_orani"]
_TAB = {}


def _baslat():
    _TAB["t"] = HatTablosu(pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv"))


def _is(arg):
    agirlik, t = arg
    satirlar = senaryo(ayar_oku(), _TAB["t"], t, risk_agirligi=agirlik)
    for r in satirlar:
        r["agirlik"] = agirlik
    return satirlar


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    isler = [(a, t) for a in ("zaman", "veri") for t in tohumlar]
    with Pool(2, initializer=_baslat) as havuz:
        sonuc = [r for p in havuz.map(_is, isler) for r in p]
    d = pd.DataFrame(sonuc)
    d.to_csv(CIKTI / "S5_ham.csv", index=False, encoding="utf-8-sig")
    g = d.groupby(["politika", "agirlik"], sort=False)[OLC]
    o = g.mean()
    yari = g.std(ddof=1) * t_dag.ppf(0.975, len(tohumlar) - 1) / np.sqrt(len(tohumlar))
    for c in OLC:
        o[c + "_gA95"] = yari[c]
    o = o.reset_index()
    o.to_csv(CIKTI / "S5_ozet.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 200)
    print(o.pivot(index="politika", columns="agirlik", values="A_acikta_orani").round(4).to_string())


if __name__ == "__main__":
    main()
