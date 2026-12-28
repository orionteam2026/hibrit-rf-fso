import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle
from src.grafik import yeni_sekil, kaydet, kural_noktalari, ortak_lejant

CIKTI = SONUC_KLASORU / "T5"
HAVA = ["acik", "pus", "orta_yagmur", "hafif_sis"]
ETIKET = ["Açık", "Pus", "Orta yağmur", "Hafif sis"]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    df = pd.concat([cok_tohumlu(ayar, hava=h, karistirma=True, JNR_dB=j)
                    for j in (10, 20) for h in HAVA], ignore_index=True)
    df.to_csv(CIKTI / "T5_ham.csv", index=False, encoding="utf-8-sig")
    oz = ozetle(df, ["JNR_dB", "hava", "kural", "kural_adi"])
    oz.to_csv(CIKTI / "T5_ozet.csv", index=False, encoding="utf-8-sig")
    print(oz[["JNR_dB", "hava", "kural", "OP", "RF_karistirmada", "SOP",
              "SinifA_guvenli_Rs1.587"]].round(4).to_string(index=False))

    for jnr in (10, 20):
        alt = oz[oz.JNR_dB == jnr]
        fig, (a1, a2) = yeni_sekil(7.6, 3.3, ncols=2)
        kural_noktalari(a1, alt, "hava", HAVA, "OP", etiketler=ETIKET, log=True)
        a1.set(title="Kesinti olasılığı (OP)", ylabel="OP (log)")
        kural_noktalari(a2, alt, "hava", HAVA, "SinifA_guvenli_Rs1.587", etiketler=ETIKET)
        a2.set(title="Sınıf-A güvenli iletim", ylabel="Oran")
        ortak_lejant(fig, a1)
        kaydet(fig, CIKTI / f"T5_cift_zorlanma_JNR{jnr}.png",
               f"RF karıştırma JNR {jnr} dB (VARSAYIM) + hava (Li2024 Tablo 4). 5 seed, %95 GA. Model sonucu.")


if __name__ == "__main__":
    main()
