import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.senaryo import cok_tohumlu, ozetle
from src.grafik import yeni_sekil, kaydet, kural_cizgileri, ortak_lejant

CIKTI = SONUC_KLASORU / "T6"
KURALLAR = ["tek_esik", "cift_esik", "cift_esik_kf_mrc"]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    kb = ayar["kanal_bilgisi"]
    parcalar = []
    for rho in kb["rho_tarama"]:
        for D in kb["gecikme_tarama_adim"]:
            parcalar.append(cok_tohumlu(ayar, hava="pus", rho_kb=rho, gecikme=D, kurallar=KURALLAR,
                                        ek_sutunlar={"rho": rho, "gecikme_adim": D,
                                                     "gecikme_ms": D * ayar["zaman"]["adim_ms"]}))
        print(f"  rho={rho} tamam")
    df = pd.concat(parcalar, ignore_index=True)
    df.to_csv(CIKTI / "T6_ham.csv", index=False, encoding="utf-8-sig")
    oz = ozetle(df, ["rho", "gecikme_ms", "kural", "kural_adi"])
    oz.to_csv(CIKTI / "T6_ozet.csv", index=False, encoding="utf-8-sig")
    print(oz[["rho", "gecikme_ms", "kural", "OP", "gecis_per_s"]].round(4).to_string(index=False))

    fig, eks = yeni_sekil(9.0, 3.1, ncols=3, sharey=True)
    for ax, rho in zip(eks, kb["rho_tarama"]):
        kural_cizgileri(ax, oz[oz.rho == rho], "gecikme_ms", "OP", kurallar=KURALLAR, log=True)
        ax.set(title=f"Kanal bilgisi korelasyonu ρ = {rho:g}", xlabel="Karar gecikmesi (ms)")
    eks[0].set_ylabel("OP (log)")
    ortak_lejant(fig, eks[0])
    kaydet(fig, CIKTI / "T6_kanal_bilgisi.png",
           "Pus, karıştırma yok. ρ = 0,5: Lei2018. Kanal uyum süresi 1 ms (Khalighi2014). Model sonucu.")


if __name__ == "__main__":
    main()
