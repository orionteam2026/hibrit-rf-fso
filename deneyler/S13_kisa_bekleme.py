import sys
from multiprocessing import Pool
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.sistem import HatTablosu, senaryo
from deneyler.S9_katman_katkisi import esli_test, ozet

CIKTI = SONUC_KLASORU / "S13"
S10 = SONUC_KLASORU / "S10"
BEKLEME_S = [30, 60, 600]
PAYLAR_DB = [0, 2, 5]
YAPILAR = [("Planlayıcılı", "onerilen"), ("Planlayıcısız", "onerilen_tahminsiz")]
OLC = ["A_acikta_orani", "A_acikta_zorunlu_payi", "A_maks_gecikme_dk", "A_ort_gecikme_dk", "AoI_fark_ort_s",
       "B_teslim_orani"]
_TAB = {}


def _is(arg):
    (ad, pol), W, pay, t = arg
    if pay not in _TAB:
        _TAB[pay] = HatTablosu(pd.read_csv(S10 / f"S10_hat_tablosu_sonuc_pay{pay}dB.csv"))
    r = senaryo(ayar_oku(), _TAB[pay], t, politikalar=[pol], azami_bekleme_s=W)[0]
    r.update(yapi=ad, W_s=W, pay_dB=pay)
    return r


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    tohumlar = ayar_oku()["sistem"]["tohumlar"]
    with Pool(2) as havuz:
        d = pd.DataFrame(havuz.map(_is, [(y, W, p, t) for y in YAPILAR for W in BEKLEME_S for p in PAYLAR_DB
                                         for t in tohumlar]))
    d.to_csv(CIKTI / "S13_ham.csv", index=False, encoding="utf-8-sig")
    grup = ["yapi", "W_s", "pay_dB"]
    o = ozet(d, grup, OLC)
    m = d.groupby(grup, sort=False)[["A_acikta_orani", "A_maks_gecikme_dk"]]
    for ad, x in (("medyan", m.median()), ("en_cok", m.max())):
        o = o.merge(x.add_suffix("_" + ad).reset_index(), on=grup)
    o.to_csv(CIKTI / "S13_ozet.csv", index=False, encoding="utf-8-sig")
    satir = []
    for pay in PAYLAR_DB:
        q = d[d.pay_dB == pay].pivot(index="tohum", columns=["yapi", "W_s"], values=["A_acikta_orani",
                                                                                     "A_maks_gecikme_dk"])
        for olcut in ("A_acikta_orani", "A_maks_gecikme_dk"):
            satir.append(dict(pay_dB=pay, olcut=olcut, a="Planlayıcısız 60 s", b="Planlayıcılı 600 s",
                              **esli_test(q[olcut]["Planlayıcısız"][60], q[olcut]["Planlayıcılı"][600])))
    s = pd.DataFrame(satir)
    s.to_csv(CIKTI / "S13_testler.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(o[[c for c in o if not c.endswith("gA95")]].round(5).to_string(index=False))
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
