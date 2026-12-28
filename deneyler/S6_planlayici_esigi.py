import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import pandas as pd
from scipy.stats import t as t_dag

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.sistem import HatTablosu, senaryo

CIKTI = SONUC_KLASORU / "S6"
DEGERLER = [0, 30, 60, 120, 300]
OLC = ["A_acikta_orani", "A_ort_gecikme_dk", "A_maks_gecikme_dk", "AoI_fark_ort_s",
       "mod_gecis_gun", "lazer_hizali_orani", "B_teslim_orani"]
_TAB = {}


def _baslat():
    _TAB["t"] = HatTablosu(pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv"))


def _is(arg):
    v, tohum = arg
    r = senaryo(ayar_oku(), _TAB["t"], tohum, politikalar=["onerilen"], asgari_pencere_s=v)[0]
    r["asgari_pencere_s"] = v
    return r


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    with Pool(initializer=_baslat) as havuz:
        d = pd.DataFrame(havuz.map(_is, [(v, t) for v in DEGERLER for t in tohumlar]))
    d.to_csv(CIKTI / "S6_ham.csv", index=False, encoding="utf-8-sig")
    g = d.groupby("asgari_pencere_s")[OLC]
    o = g.mean()
    yari = g.std(ddof=1) * t_dag.ppf(0.975, len(tohumlar) - 1) / len(tohumlar) ** 0.5
    for c in OLC:
        o[c + "_gA95"] = yari[c]
    o.to_csv(CIKTI / "S6_planlayici_esigi.csv", encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    print(o[OLC].round(4).to_string())


if __name__ == "__main__":
    main()
