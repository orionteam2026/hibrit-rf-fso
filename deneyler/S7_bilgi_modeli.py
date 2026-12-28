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

CIKTI = SONUC_KLASORU / "S7"
MODELLER = ["ideal", "gercekci", "bilgisiz"]
POL = ["onerilen", "onerilen_tahminsiz", "cift_esik_oncelikli"]
OLC = ["A_acikta_orani", "A_ort_gecikme_dk", "A_maks_gecikme_dk", "AoI_fark_ort_s", "A_zorunlu_orani",
       "A_acikta_zorunlu_payi", "A_teslim_orani", "B_teslim_orani"]
_TAB = {}


def _baslat():
    _TAB["t"] = HatTablosu(pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv"))


def _is(arg):
    model, W, t = arg
    kw = dict(bilgi_modeli=model)
    if W is not None:
        kw["azami_bekleme_s"] = W
    satirlar = senaryo(ayar_oku(), _TAB["t"], t, politikalar=POL, **kw)
    for r in satirlar:
        r["W_s"] = ayar_oku()["sistem"]["yuk"]["kritik_azami_bekleme_s"] if W is None else W
    return satirlar


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    isler = [(m, W, t) for m in MODELLER for W in (None, float("inf")) for t in tohumlar]
    with Pool(2, initializer=_baslat) as havuz:
        sonuc = [r for p in havuz.map(_is, isler) for r in p]
    d = pd.DataFrame(sonuc)
    d.to_csv(CIKTI / "S7_ham.csv", index=False, encoding="utf-8-sig")
    g = d.groupby(["W_s", "bilgi_modeli", "politika"], sort=False)[OLC]
    o = g.mean()
    yari = g.std(ddof=1) * t_dag.ppf(0.975, len(tohumlar) - 1) / np.sqrt(len(tohumlar))
    for c in OLC:
        o[c + "_gA95"] = yari[c]
    o = o.reset_index()
    o.to_csv(CIKTI / "S7_ozet.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    print(o[["W_s", "bilgi_modeli", "politika", "A_acikta_orani", "A_acikta_orani_gA95", "A_maks_gecikme_dk",
             "AoI_fark_ort_s", "A_zorunlu_orani"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
