import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, kopyala, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle
from src.grafik import yeni_sekil, kaydet, kural_cizgileri, ortak_lejant

CIKTI = SONUC_KLASORU / "T4"


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar0 = ayar_oku()
    Rs = ayar0["dinleme"]["Rs_tarama_bit_s_Hz"]
    parcalar = []
    for isb in [True, False]:
        ayar = kopyala(ayar0)
        ayar["dinleme"]["isbirlikli"] = isb
        for fark in ayar["dinleme"]["fark_tarama_dB"]:
            for hava in ["acik", "pus"]:
                for jam in [False, True]:
                    parcalar.append(cok_tohumlu(
                        ayar, hava=hava, karistirma=jam, fark_dB=fark, Rs_listesi=Rs,
                        ek_sutunlar={"fark_dB": fark, "isbirlikli": isb}))
        print(f"  isbirlikli={isb} tamam")
    df = pd.concat(parcalar, ignore_index=True)
    df.to_csv(CIKTI / "T4_ham.csv", index=False, encoding="utf-8-sig")

    sop_sutun = [f"SOP_Rs{r:g}" for r in Rs]
    oz = ozetle(df, ["isbirlikli", "fark_dB", "hava", "karistirma", "kural", "kural_adi"],
                tuple(sop_sutun) + ("OP",))
    oz.to_csv(CIKTI / "T4_ozet.csv", index=False, encoding="utf-8-sig")

    uzun = []
    for _, r in oz.iterrows():
        for rs in Rs:
            uzun.append(dict(isbirlikli=r.isbirlikli, fark_dB=r.fark_dB, hava=r.hava,
                             karistirma=r.karistirma, kural=r.kural, Rs=rs,
                             SOP=r[f"SOP_Rs{rs:g}"], SOP_gA95=r[f"SOP_Rs{rs:g}_gA95"]))
    uzun = pd.DataFrame(uzun)
    uzun.to_csv(CIKTI / "T4_sop_uzun.csv", index=False, encoding="utf-8-sig")

    isb = uzun[uzun.isbirlikli == True]
    print(isb[(isb.Rs == 1.587) & (~isb.karistirma)][["fark_dB", "hava", "kural", "SOP"]]
          .round(4).to_string(index=False))

    for hava, ad in [("acik", "Açık hava"), ("pus", "Pus")]:
        fig, eks = yeni_sekil(7.4, 3.2, ncols=2, sharey=True)
        for ax, fark in zip(eks, ayar0["dinleme"]["fark_tarama_dB"]):
            alt = isb[(isb.hava == hava) & (isb.fark_dB == fark) & (~isb.karistirma)]
            kural_cizgileri(ax, alt, "Rs", "SOP", log=True)
            ax.set_xscale("log")
            ax.set(title=f"Dinleyici {fark} dB zayıf", xlabel="Hedef gizlilik hızı Rs (bit/s/Hz)")
        eks[0].set_ylabel("SOP (log)")
        ortak_lejant(fig, eks[0], baslik=f"{ad}, karıştırma yok")
        kaydet(fig, CIKTI / f"T4_sop_{hava}.png",
               "Fark değerleri Song2024 durum 1 ve 2; Rs değerleri Erdogan2022, Lei2018, Song2024. "
               "İşbirlikli dinleyici. Model sonucu.")

    k = oz[(oz.kural == "cift_esik_kf_mrc")][["isbirlikli", "fark_dB", "hava", "karistirma",
                                               "SOP_Rs1.587"]]
    k.to_csv(CIKTI / "T4_isbirligi_etkisi.csv", index=False, encoding="utf-8-sig")
    print(k.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
