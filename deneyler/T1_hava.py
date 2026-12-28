import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle
from src.grafik import yeni_sekil, kaydet, kural_noktalari, ortak_lejant

CIKTI = SONUC_KLASORU / "T1"
HAVA = ["acik", "pus", "orta_yagmur", "siddetli_yagmur", "hafif_sis", "orta_sis"]
ETIKET = ["Açık", "Pus", "Orta\nyağmur", "Şiddetli\nyağmur", "Hafif\nsis", "Orta\nsis"]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    parcalar = []
    for katman in ayar["hava"]["katman_kalinligi_tarama_km"]:
        for h in HAVA:
            parcalar.append(cok_tohumlu(ayar, hava=h, katman_km=katman,
                                        ek_sutunlar={"katman_km": katman}))
        print(f"  katman {katman} km tamam")
    df = pd.concat(parcalar, ignore_index=True)
    df.to_csv(CIKTI / "T1_ham.csv", index=False, encoding="utf-8-sig")
    oz = ozetle(df, ["katman_km", "hava", "kural", "kural_adi"])
    ort_snr = df.groupby(["katman_km", "hava"])["FSO_ort_snr_dB"].first().rename("FSO_ort_snr_dB")
    oz = oz.merge(ort_snr.reset_index(), on=["katman_km", "hava"])
    oz.to_csv(CIKTI / "T1_ozet.csv", index=False, encoding="utf-8-sig")
    print(oz[oz.katman_km == 1.0][["hava", "kural", "FSO_ort_snr_dB", "OP", "gecis_per_s",
                                    "veri_hizi_Mbps", "SOP"]].round(4).to_string(index=False))

    for katman in ayar["hava"]["katman_kalinligi_tarama_km"]:
        alt = oz[oz.katman_km == katman]
        fig, (a1, a2) = yeni_sekil(7.6, 3.4, ncols=2)
        kural_noktalari(a1, alt, "hava", HAVA, "OP", etiketler=ETIKET, log=True)
        a1.set(title="Kesinti olasılığı (OP)", ylabel="OP (log)")
        alt2 = alt.assign(veri_hizi_Gbps=alt.veri_hizi_Mbps / 1e3,
                          veri_hizi_Gbps_gA95=alt.veri_hizi_Mbps_gA95 / 1e3)
        kural_noktalari(a2, alt2, "hava", HAVA, "veri_hizi_Gbps", etiketler=ETIKET)
        a2.set(title="Ortalama veri hızı", ylabel="Gbit/s")
        a1.tick_params(axis="x", labelsize=7)
        a2.tick_params(axis="x", labelsize=7)
        ortak_lejant(fig, a1)
        kaydet(fig, CIKTI / f"T1_hava_katman{katman:g}km.png",
               f"Hava katmanı {katman:g} km (VARSAYIM; Shah2021: 1-2 km). Zayıflama: Li2024 Tablo 4. "
               "5 seed, %95 GA. Model sonucu.")


if __name__ == "__main__":
    main()
