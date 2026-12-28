import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, kopyala, SONUC_KLASORU
from src.senaryo import cok_tohumlu

CIKTI = SONUC_KLASORU / "S1"
HAVA = ["acik", "pus", "orta_yagmur", "siddetli_yagmur", "hafif_sis", "orta_sis"]
SALDIRI = [("yok", None), ("JNR10", 10), ("JNR20", 20)]
TEMEL_OLCUTLER = ["veri_hizi_Mbps", "OP", "SinifA_guvenli_Rs1.587", "RF_karistirmada",
                  "FSO_orani", "RF_orani", "MRC_orani", "gecis_per_s", "SOP"]


def bilgi_sutunlari(ayar):
    s = ["guv_veri", "saldiri_saniye_orani"]
    for e in ayar["dinleme"]["gizlilik_payi_tarama"]:
        for a in ("alg", "algyok"):
            s += [f"{o}_e{e:g}_{a}" for o in ("K_oran", "K_hiz_Mbps", "K_risk", "D_risk",
                                              "K_risk_veri", "D_risk_veri")]
        s += [f"esik_{m}_dB_e{e:g}" for m in ("FSO", "RF", "MRC")]
    return s


OLCUTLER = TEMEL_OLCUTLER + bilgi_sutunlari(ayar_oku())
GENIS_ESIK = {"tek_dB": 7.0, "alt_dB": 6.0, "ust_dB": 9.0}


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar0 = ayar_oku()
    surekli = kopyala(ayar0)
    surekli["karistirma"]["baslama_olasiligi"] = 1.0
    surekli["karistirma"]["devam_olasiligi"] = 1.0
    parcalar = []
    for ad, jnr in SALDIRI:
        for h in HAVA:
            a = ayar0 if jnr is None else surekli
            df = cok_tohumlu(a, hava=h, karistirma=jnr is not None, JNR_dB=jnr,
                             tohumlar=[2, 3, 4], ek_sutunlar={"saldiri": ad})
            parcalar.append(df)
            dg = cok_tohumlu(a, hava=h, karistirma=jnr is not None, JNR_dB=jnr,
                             tohumlar=[2, 3, 4], ek_sutunlar={"saldiri": ad},
                             esikler=GENIS_ESIK, kurallar=["cift_esik_kf_mrc"])
            dg["kural"] = "cift_esik_kf_mrc_genis"
            parcalar.append(dg)
        print(f"  saldiri={ad} tamam", flush=True)
    ham = pd.concat(parcalar, ignore_index=True)
    tablo = ham.groupby(["saldiri", "hava", "kural"])[OLCUTLER].mean().reset_index()
    tablo.to_csv(CIKTI / "S1_hat_tablosu.csv", index=False, encoding="utf-8-sig")
    goster = tablo[tablo.kural.isin(["sadece_rf", "sadece_fso", "cift_esik_kf_mrc"])]
    print(goster[["saldiri", "hava", "kural", "veri_hizi_Mbps", "OP", "SinifA_guvenli_Rs1.587"]]
          .round(4).to_string(index=False))


if __name__ == "__main__":
    main()
