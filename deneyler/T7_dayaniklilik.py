import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, kopyala, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle
from src.grafik import yeni_sekil, kaydet, kural_cizgileri, kural_noktalari, ortak_lejant

CIKTI = SONUC_KLASORU / "T7"
KURALLAR = ["sadece_rf", "tek_esik", "cift_esik", "cift_esik_kf_mrc"]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar0 = ayar_oku()

    p = []
    for tau in ayar0["zaman"]["uyum_suresi_tarama_ms"]:
        for h in ["acik", "pus"]:
            p.append(cok_tohumlu(ayar0, hava=h, uyum_suresi_ms=tau, kurallar=KURALLAR,
                                 ek_sutunlar={"uyum_suresi_ms": tau}))
    uyum = ozetle(pd.concat(p, ignore_index=True), ["uyum_suresi_ms", "hava", "kural", "kural_adi"])
    uyum.to_csv(CIKTI / "T7_uyum_suresi.csv", index=False, encoding="utf-8-sig")
    print("1) uyum suresi tamam")

    p = []
    for ceza in [0, 1, 5]:
        ayar = kopyala(ayar0)
        ayar["esikler"]["gecis_kaybi_adim"] = ceza
        for h in ["acik", "pus"]:
            p.append(cok_tohumlu(ayar, hava=h, kurallar=KURALLAR,
                                 ek_sutunlar={"gecis_kaybi_ms": ceza * ayar["zaman"]["adim_ms"]}))
    ceza = ozetle(pd.concat(p, ignore_index=True), ["gecis_kaybi_ms", "hava", "kural", "kural_adi"])
    ceza.to_csv(CIKTI / "T7_gecis_kaybi.csv", index=False, encoding="utf-8-sig")
    print(ceza[["gecis_kaybi_ms", "hava", "kural", "OP", "gecis_per_s", "veri_hizi_Mbps"]]
          .round(4).to_string(index=False))

    stres = ozetle(cok_tohumlu(ayar0, hava="acik", turb_override=ayar0["stres_testi"]["guclu_turbulans"]),
                   ["kural", "kural_adi"])
    stres.to_csv(CIKTI / "T7_guclu_turbulans.csv", index=False, encoding="utf-8-sig")
    print(stres[["kural", "OP", "gecis_per_s", "SOP"]].round(4).to_string(index=False))

    fig, eks = yeni_sekil(7.4, 3.2, ncols=2, sharey=True)
    for ax, (h, ad) in zip(eks, [("acik", "Açık hava"), ("pus", "Pus")]):
        kural_cizgileri(ax, ceza[ceza.hava == h], "gecis_kaybi_ms", "OP", kurallar=KURALLAR, log=True)
        ax.set(title=ad, xlabel="Her hat değişiminin kesinti süresi (ms)")
    eks[0].set_ylabel("OP (log)")
    ortak_lejant(fig, eks[0], ncol=4)
    kaydet(fig, CIKTI / "T7_gecis_kaybi.png",
           "Geçiş kaybı VARSAYIM (kaynakta yok). 5 seed, %95 GA. Model sonucu.")

    fig, eks = yeni_sekil(7.4, 3.2, ncols=2)
    alt = uyum[uyum.hava == "pus"]
    kural_noktalari(eks[0], alt, "uyum_suresi_ms", [0.1, 1.0, 10.0], "gecis_per_s",
                    kurallar=KURALLAR, etiketler=["0,1", "1", "10"], log=True)
    eks[0].set(title="Saniyedeki hat değişimi (pus)", xlabel="Kanal uyum süresi (ms)",
               ylabel="Değişim / s (log)")
    kural_noktalari(eks[1], alt, "uyum_suresi_ms", [0.1, 1.0, 10.0], "OP",
                    kurallar=KURALLAR, etiketler=["0,1", "1", "10"], log=True)
    eks[1].set(title="Kesinti olasılığı (pus)", xlabel="Kanal uyum süresi (ms)", ylabel="OP (log)")
    ortak_lejant(fig, eks[0], ncol=4)
    kaydet(fig, CIKTI / "T7_uyum_suresi.png",
           "Uyum süresi aralığı: Khalighi2014 (0,1-10 ms). 5 seed, %95 GA. Model sonucu.")


if __name__ == "__main__":
    main()
