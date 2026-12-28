import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.ayarlar import ayar_oku, kopyala, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle

CIKTI = SONUC_KLASORU / "T8"
HAVA = ["acik", "pus", "orta_yagmur", "hafif_sis"]
KURALLAR = ["sadece_rf", "cift_esik", "cift_esik_kf_mrc"]


def chernoff_log10(q, n, p):
    kl = q * np.log(q / p) + (1 - q) * np.log((1 - q) / (1 - p))
    return float(-n * kl / np.log(10))


def surekli_ayar(ayar):
    a = kopyala(ayar)
    a["karistirma"]["baslama_olasiligi"] = 1.0
    a["karistirma"]["devam_olasiligi"] = 1.0
    return a


def uzun_bicim(oz, eps_listesi, grup):
    satir = []
    for _, r in oz.iterrows():
        for e in eps_listesi:
            x = {k: r[k] for k in grup}
            x["eps"] = e
            for o in ("K_oran", "K_hiz_Mbps", "K_risk", "D_risk"):
                x[o] = r[f"{o}_e{e:g}_alg"]
                x[o + "_gA95"] = r[f"{o}_e{e:g}_alg_gA95"]
            for m in ("FSO", "RF", "MRC"):
                x[f"esik_{m}_dB"] = r[f"esik_{m}_dB_e{e:g}"]
            x["SinifA_guvenli"] = r["SinifA_guvenli_Rs1.587"]
            x["OP"] = r["OP"]
            x["veri_hizi_Mbps"] = r["veri_hizi_Mbps"]
            satir.append(x)
    return pd.DataFrame(satir)


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    eps_l = ayar["dinleme"]["gizlilik_payi_tarama"]
    sutun = ["OP", "veri_hizi_Mbps", "SinifA_guvenli_Rs1.587", "saldiri_saniye_orani"]
    for e in eps_l:
        sutun += [f"{o}_e{e:g}_alg" for o in ("K_oran", "K_hiz_Mbps", "K_risk", "D_risk")]
        sutun += [f"esik_{m}_dB_e{e:g}" for m in ("FSO", "RF", "MRC")]

    parca = []
    for h in HAVA:
        parca.append(cok_tohumlu(ayar, hava=h, kurallar=KURALLAR, ek_sutunlar={"saldiri": "yok"}))
        parca.append(cok_tohumlu(surekli_ayar(ayar), hava=h, karistirma=True, kurallar=KURALLAR,
                                 ek_sutunlar={"saldiri": f"JNR{ayar['karistirma']['JNR_dB']:g}"}))
        print(f"  A: {h} tamam", flush=True)
    oz = ozetle(pd.concat(parca, ignore_index=True), ["saldiri", "hava", "kural", "kural_adi"], sutun)
    uzun = uzun_bicim(oz, eps_l, ["saldiri", "hava", "kural", "kural_adi"])
    uzun.to_csv(CIKTI / "T8_kabul.csv", index=False, encoding="utf-8-sig")

    satir = []
    yok = cok_tohumlu(ayar, hava="acik", kurallar=["sadece_rf"])
    n_blok = len(yok) * ayar["zaman"]["adim_sayisi"] * ayar["zaman"]["adim_ms"] / 1000
    pfa = ayar["karistirma"]["yanlis_alarm"]
    blok = int(round(1000 / ayar["zaman"]["adim_ms"]))
    esik = ayar["karistirma"]["saniye_karar_esigi"]
    satir.append(dict(JNR_dB=np.nan, durum="saldiri yok", saldiri_sayilan_saniye=yok.saldiri_saniye_orani.mean(),
                      saniye_sayisi=n_blok,
                      chernoff_log10_ust_sinir=chernoff_log10(esik, blok, pfa)))
    for jnr in ayar["karistirma"]["JNR_tarama_dB"]:
        d = cok_tohumlu(surekli_ayar(ayar), hava="acik", karistirma=True, JNR_dB=jnr, kurallar=["sadece_rf"])
        satir.append(dict(JNR_dB=jnr, durum="sürekli saldırı", saldiri_sayilan_saniye=d.saldiri_saniye_orani.mean(),
                          saniye_sayisi=n_blok, ornek_Pd=d.Pd.mean()))
    sk = pd.DataFrame(satir)
    sk.to_csv(CIKTI / "T8_saniye_karari.csv", index=False, encoding="utf-8-sig")
    print("  B tamam", flush=True)

    parca = []
    adim_ms = ayar["zaman"]["adim_ms"]
    for h in ["acik", "pus"]:
        for rho in ayar["kanal_bilgisi"]["rho_tarama"]:
            parca.append(cok_tohumlu(ayar, hava=h, kurallar=["cift_esik_kf_mrc"], rho_kb=rho,
                                     ek_sutunlar={"rho": rho, "gecikme_ms": 0.0}))
        for g in ayar["kanal_bilgisi"]["gecikme_tarama_adim"]:
            if g == 0:
                continue
            parca.append(cok_tohumlu(ayar, hava=h, kurallar=["cift_esik_kf_mrc"], gecikme=g,
                                     ek_sutunlar={"rho": 1.0, "gecikme_ms": g * adim_ms}))
    grup_c = ["rho", "gecikme_ms", "hava", "kural", "kural_adi"]
    oz_c = ozetle(pd.concat(parca, ignore_index=True), grup_c, sutun)
    uzun_c = uzun_bicim(oz_c, eps_l, grup_c)
    uzun_c.to_csv(CIKTI / "T8_olcum.csv", index=False, encoding="utf-8-sig")
    print("  C tamam", flush=True)

    pd.set_option("display.width", 220)
    e0 = ayar["dinleme"]["gizlilik_payi_eps"]
    print(uzun[uzun.eps == e0][["saldiri", "hava", "kural", "K_oran", "K_hiz_Mbps", "K_risk", "D_risk",
                                "SinifA_guvenli"]].round(4).to_string(index=False))
    print(sk.round(6).to_string(index=False))
    print(uzun_c[uzun_c.eps == e0][["rho", "gecikme_ms", "hava", "K_oran", "K_risk", "D_risk"]]
          .round(4).to_string(index=False))


if __name__ == "__main__":
    main()
