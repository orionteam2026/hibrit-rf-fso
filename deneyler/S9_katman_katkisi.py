import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import numpy as np
import pandas as pd
from scipy.stats import t as t_dag, ttest_rel, wilcoxon

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.sistem import HatTablosu, senaryo

CIKTI = SONUC_KLASORU / "S9"
# Her satır: ad, politika, lazer hizalıyken kullanılan hat kuralı
YAPILAR = [
    ("Çift eşik + öncelik", "cift_esik_oncelikli", "cift_esik"),
    ("Yalnız Katman 3", "onerilen_tahminsiz", "cift_esik"),
    ("Katman 2 + 3", "onerilen_tahminsiz", "cift_esik_kf_mrc"),
    ("Katman 1 + 3", "onerilen", "cift_esik"),
    ("Katman 1 + 2 + 3 (önerilen)", "onerilen", "cift_esik_kf_mrc"),
]
OLC = ["A_acikta_orani", "A_acikta_zorunlu_payi", "A_maks_gecikme_dk", "AoI_fark_ort_s", "B_teslim_orani",
       "ort_kesinti"]
_TAB = {}


def _baslat(df):
    _TAB["t"] = HatTablosu(df)


def _is(arg):
    (ad, pol, kural), t = arg
    r = senaryo(ayar_oku(), _TAB["t"], t, politikalar=[pol], onerilen_kurali=kural)[0]
    r["yapi"] = ad
    return r


def ozet(d, grup, olc=OLC):
    g = d.groupby(grup, sort=False)[olc]
    o, n = g.mean(), g.count()
    yari = g.std(ddof=1) * t_dag.ppf(0.975, n - 1) / np.sqrt(n)
    for c in olc:
        o[c + "_gA95"] = yari[c]
    return o.reset_index()


def esli_test(a, b):
    f = np.asarray(a) - np.asarray(b)
    if np.all(f == 0):
        return dict(fark=0.0, kucuk=0, esit=len(f), buyuk=0, p_t=np.nan, p_w=np.nan)
    return dict(fark=f.mean(), kucuk=int((f < 0).sum()), esit=int((f == 0).sum()), buyuk=int((f > 0).sum()),
                p_t=ttest_rel(a, b).pvalue, p_w=wilcoxon(f[f != 0]).pvalue)


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tab = pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv")
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    with Pool(2, initializer=_baslat, initargs=(tab,)) as havuz:
        d = pd.DataFrame(havuz.map(_is, [(y, t) for y in YAPILAR for t in tohumlar]))
    d.to_csv(CIKTI / "S9_ham.csv", index=False, encoding="utf-8-sig")
    o = ozet(d, ["yapi"])
    o.to_csv(CIKTI / "S9_ozet.csv", index=False, encoding="utf-8-sig")
    p = d.pivot(index="tohum", columns="yapi", values="A_acikta_orani")
    satir = []
    for a, b in [("Yalnız Katman 3", "Çift eşik + öncelik"), ("Katman 2 + 3", "Yalnız Katman 3"),
                 ("Katman 1 + 2 + 3 (önerilen)", "Yalnız Katman 3")]:
        satir.append(dict(a=a, b=b, **esli_test(p[a], p[b])))
    s = pd.DataFrame(satir)
    s.to_csv(CIKTI / "S9_testler.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(o.round(5).to_string(index=False))
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
