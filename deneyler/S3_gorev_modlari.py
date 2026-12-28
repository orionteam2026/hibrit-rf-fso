import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.sistem import HatTablosu, senaryo

CIKTI = SONUC_KLASORU / "S3"
BEKLEME = [0, 10, 30, 60, 120, 300, 600, 1800, float("inf")]
MODLAR = {
    "Kritik komut": dict(azami_bekleme_s=float("inf")),
    "Dengeli (temel)": dict(azami_bekleme_s=600),
    "Afet": dict(azami_bekleme_s=30),
    "Büyük veri": dict(azami_bekleme_s=600, onerilen_kurali="cift_esik_kf_mrc_genis"),
}
OLCUT = ["A_acikta_orani", "A_ort_gecikme_dk", "A_maks_gecikme_dk", "B_teslim_orani", "Alim_yasi_ort_s",
         "Alim_yasi_p95_s", "Alim_yasi_maks_s", "AoI_fark_ort_s", "AoI_ort_saat", "Eb_pJ", "mod_gecis_gun",
         "ort_kesinti", "A_teslim_orani", "A_zorunlu_orani", "A_acikta_zorunlu_payi"]
_AYAR = _TABLO = None


def _baslat():
    global _AYAR, _TABLO
    _AYAR = ayar_oku()
    _TABLO = HatTablosu(pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv"))


def _is(arg):
    deney, etiket, politikalar, degisiklik, tohum = arg
    satir = senaryo(_AYAR, _TABLO, tohum, politikalar=politikalar, **degisiklik)
    for r in satir:
        r.update(deney=deney, etiket=etiket)
    return satir


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    tohumlar = ayar["sistem"]["tohumlar"]
    isler = []
    for W in BEKLEME:
        for t in tohumlar:
            isler.append(("pareto", str(W), ["onerilen", "onerilen_tahminsiz"], dict(azami_bekleme_s=W), t))
    for ad, d in MODLAR.items():
        for t in tohumlar:
            isler.append(("mod", ad, ["onerilen"], d, t))
    for t in tohumlar:
        isler.append(("mod", "Çift eşik + öncelik", ["cift_esik_oncelikli"], {}, t))
    print(f"{len(isler)} is", flush=True)
    with Pool(2, initializer=_baslat) as havuz:
        satirlar = [r for parca in havuz.imap(_is, isler, chunksize=4) for r in parca]
    ham = pd.DataFrame(satirlar)
    ham["azami_bekleme_s"] = ham.get("azami_bekleme_s", np.nan)
    ham.to_csv(CIKTI / "S3_ham.csv", index=False, encoding="utf-8-sig")
    from scipy.stats import t as t_dag
    g = ham.groupby(["deney", "etiket", "politika"], sort=False)[OLCUT]
    ort, ss, n = g.mean(), g.std(ddof=1), g.count()
    yari = ss * t_dag.ppf(0.975, n - 1) / np.sqrt(n)
    oz = ort.copy()
    for o in OLCUT:
        oz[o + "_gA95"] = yari[o]
    oz = oz.reset_index()
    oz.to_csv(CIKTI / "S3_ozet.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    print(oz[["deney", "etiket", "politika", "A_acikta_orani", "A_acikta_orani_gA95", "A_ort_gecikme_dk",
              "A_maks_gecikme_dk", "Alim_yasi_p95_s", "Alim_yasi_maks_s", "AoI_fark_ort_s", "Eb_pJ",
              "ort_kesinti"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
