import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import numpy as np
import pandas as pd
from scipy import stats

from src.ayarlar import SONUC_KLASORU

ALFA = 0.05
TOLERANS_TB = 1e-9
OPTIK = ["sadece_fso_sakla", "hava_duyarli", "tek_esik", "cift_esik", "cift_esik_oncelikli",
         "onerilen", "onerilen_tahminsiz", "onerilen_siniflamasiz"]


def senaryo(d, yuk, carpan=1.0):
    return d[(d.deney == "tarama") & (d.buyuk_TB_gun == yuk) & (d.sure_carpani == carpan)]


def esle(df, a, b, olcut):
    x = df[df.politika == a].set_index("tohum")[olcut]
    y = df[df.politika == b].set_index("tohum")[olcut]
    ortak = x.index.intersection(y.index)
    return x.loc[ortak].values, y.loc[ortak].values


def test(hip, aciklama, x, y, olcut, aileye=True):
    fark = x - y
    if np.allclose(fark, 0):
        t_p = w_p = 1.0
    else:
        t_p = float(stats.ttest_rel(x, y).pvalue)
        w_p = float(stats.wilcoxon(x, y).pvalue)
    return dict(hipotez=hip, karsilastirma=aciklama, olcut=olcut, n_seed=len(x),
                ort_a=x.mean(), ort_b=y.mean(), ort_fark=fark.mean(),
                a_kucuk_seed=int((fark < 0).sum()), esit_seed=int((fark == 0).sum()),
                a_buyuk_seed=int((fark > 0).sum()), p_t=t_p, p_wilcoxon=w_p, aile=aileye)


def holm(p):
    p = np.asarray(p, float)
    sira = np.argsort(p)
    m = len(p)
    duz = np.empty(m)
    onceki = 0.0
    for k, i in enumerate(sira):
        onceki = max(onceki, min(1.0, (m - k) * p[i]))
        duz[i] = onceki
    return duz


def main():
    d = pd.read_csv(SONUC_KLASORU / "S2" / "S2_ham.csv")
    taban = senaryo(d, 1.0)
    satir = []
    x, y = esle(taban, "onerilen", "cift_esik_oncelikli", "A_acikta_orani")
    satir.append(test("H1", "önerilen − çift eşik + öncelik (1 TB/gün)", x, y, "A_acikta_orani"))
    yuk = senaryo(d, 4.8)
    for p in OPTIK:
        x, y = esle(yuk, p, "sadece_rf", "B_teslim_orani")
        satir.append(test("H3", f"{p} − sadece RF (4,8 TB/gün)", x, y, "B_teslim_orani"))
    x, y = esle(taban, "onerilen", "onerilen_tahminsiz", "A_maks_gecikme_dk")
    satir.append(test("H4", "önerilen − önerilen − planlayıcı (1 TB/gün)", x, y, "A_maks_gecikme_dk"))
    x, y = esle(taban, "onerilen", "onerilen_tahminsiz", "A_acikta_orani")
    satir.append(test("H4-güvenlik", "önerilen − önerilen − planlayıcı (1 TB/gün)", x, y,
                      "A_acikta_orani", aileye=False))

    t = pd.DataFrame(satir)
    aile = t.aile
    t["p_t_holm"] = np.nan
    t["p_wilcoxon_holm"] = np.nan
    t.loc[aile, "p_t_holm"] = holm(t.loc[aile, "p_t"].values)
    t.loc[aile, "p_wilcoxon_holm"] = holm(t.loc[aile, "p_wilcoxon"].values)
    t["anlamli_holm"] = (t.p_t_holm < ALFA) & (t.p_wilcoxon_holm < ALFA)

    h2 = []
    for L in sorted(d.buyuk_TB_gun.dropna().unique()):
        x, y = esle(senaryo(d, L), "onerilen", "cift_esik_oncelikli", "B_teslim_TB_gun")
        h2.append(dict(hipotez="H2", karsilastirma=f"önerilen − çift eşik + öncelik ({L:g} TB/gün)",
                       olcut="B_teslim_TB_gun", n_seed=len(x), ort_a=x.mean(), ort_b=y.mean(),
                       ort_fark=(x - y).mean(), en_kucuk_fark=float((x - y).min()),
                       en_buyuk_mutlak_fark=float(np.abs(x - y).max()), tolerans=TOLERANS_TB,
                       dusurmez=bool((x - y).min() > -TOLERANS_TB)))
    t = pd.concat([t, pd.DataFrame(h2)], ignore_index=True)
    t.to_csv(SONUC_KLASORU / "istatistik_testleri.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(t.drop(columns=["aile"]).to_string(index=False))


if __name__ == "__main__":
    main()
