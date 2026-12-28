import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle
from src.grafik import yeni_sekil, kaydet, kural_cizgileri, ortak_lejant

CIKTI = SONUC_KLASORU / "T3"
OLCUTLER = ("OP", "SOP", "SR", "gecis_per_s", "veri_hizi_Mbps", "RF_karistirmada",
            "SinifA_guvenli_Rs1.587", "Pd", "Pfa")


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    parcalar = []
    for hava in ["acik", "pus"]:
        for jnr in ayar["karistirma"]["JNR_tarama_dB"]:
            parcalar.append(cok_tohumlu(ayar, hava=hava, karistirma=True, JNR_dB=jnr))
        print(f"  {hava} tamam")
    df = pd.concat(parcalar, ignore_index=True)
    df.to_csv(CIKTI / "T3_ham.csv", index=False, encoding="utf-8-sig")
    oz = ozetle(df, ["hava", "JNR_dB", "kural", "kural_adi"], OLCUTLER)
    oz.to_csv(CIKTI / "T3_ozet.csv", index=False, encoding="utf-8-sig")

    ded = oz[oz.kural == "tek_esik"][["hava", "JNR_dB", "Pd", "Pfa"]]
    ded.to_csv(CIKTI / "T3_dedektor.csv", index=False, encoding="utf-8-sig")
    print(ded.round(4).to_string(index=False))
    print(oz[oz.hava == "pus"][["JNR_dB", "kural", "OP", "RF_karistirmada",
                                "SinifA_guvenli_Rs1.587"]].round(4).to_string(index=False))

    for hava, ad in [("acik", "Açık hava"), ("pus", "Pus")]:
        alt = oz[oz.hava == hava]
        fig, (a1, a2, a3) = yeni_sekil(9.0, 3.1, ncols=3)
        kural_cizgileri(a1, alt, "JNR_dB", "RF_karistirmada")
        a1.set(title="Saldırı anında RF kullanımı", xlabel="JNR (dB)", ylabel="Oran")
        kural_cizgileri(a2, alt, "JNR_dB", "OP", log=True)
        a2.set(title="Kesinti olasılığı (OP)", xlabel="JNR (dB)", ylabel="OP (log)")
        kural_cizgileri(a3, alt, "JNR_dB", "SinifA_guvenli_Rs1.587")
        a3.set(title="Sınıf-A güvenli iletim", xlabel="JNR (dB)", ylabel="Oran")
        ortak_lejant(fig, a1, baslik=ad)
        kaydet(fig, CIKTI / f"T3_karistirma_{hava}.png",
               "JNR ve saldırı sıklığı VARSAYIM (kaynakta yok). Dedektör: Zeng2026 AGC, Pfa %1. "
               "Sınıf-A: kesinti yok, Cs ≥ Rs ve saldırı altındaki RF kullanılmıyor. Model sonucu.")


if __name__ == "__main__":
    main()
