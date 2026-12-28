import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.kanal import Kanal
from src.saldiri import karistirma_uygula
from src.kurallar import tek_esik, cift_esik
from src.olcutler import olc
from src.senaryo import ESIK_DOSYASI
from src.grafik import yeni_sekil, kaydet, plt, YAZI

CIKTI = SONUC_KLASORU / "T2"
AYAR_KOSULLARI = [("acik", 1.0), ("acik", 2.0), ("pus", 1.0)]
TOLERANS = 1.10


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    e = ayar["esikler"]
    tohum = ayar["tekrar"]["ayar_tohumu"]
    satir = []
    for hava, katman in AYAR_KOSULLARI:
        k = Kanal(ayar, hava, tohum=tohum, katman_km=katman)
        jam = karistirma_uygula(k, ayar, aktif=False)
        for th in e["tek_esik_tarama_dB"]:
            m = olc(tek_esik(k.gF_kb, th), k, jam, ayar)
            satir.append(dict(hava=hava, katman_km=katman, kural="tek_esik",
                              alt_dB=th, bant_dB=0, **m))
        for alt in e["alt_esik_tarama_dB"]:
            for bant in e["bant_tarama_dB"]:
                m = olc(cift_esik(k.gF_kb, alt, alt + bant), k, jam, ayar)
                satir.append(dict(hava=hava, katman_km=katman, kural="cift_esik",
                                  alt_dB=alt, bant_dB=bant, **m))
        print(f"  {hava} / {katman} km tamam")
    df = pd.DataFrame(satir)
    df.to_csv(CIKTI / "T2_tarama_tum.csv", index=False, encoding="utf-8-sig")

    ort = (df.groupby(["kural", "alt_dB", "bant_dB"])[["OP", "SR", "gecis_per_s", "veri_hizi_Mbps", "SOP"]]
           .mean().reset_index())
    ort.to_csv(CIKTI / "T2_tarama_ortalama.csv", index=False, encoding="utf-8-sig")

    tek = ort[ort.kural == "tek_esik"]
    en_iyi_tek = tek.loc[tek.OP.idxmin()]
    cift = ort[ort.kural == "cift_esik"]
    uygun = cift[cift.OP <= TOLERANS * en_iyi_tek.OP]
    secilen = (uygun.loc[uygun.SR.idxmin()] if len(uygun) else cift.loc[cift.OP.idxmin()])
    sonuc = dict(tek_dB=float(en_iyi_tek.alt_dB), alt_dB=float(secilen.alt_dB),
                 ust_dB=float(secilen.alt_dB + secilen.bant_dB),
                 kaynak=f"T2 taramasi, ayar seed'i {tohum}",
                 tek_OP=float(en_iyi_tek.OP), tek_SR=float(en_iyi_tek.SR),
                 cift_OP=float(secilen.OP), cift_SR=float(secilen.SR),
                 kural_tolerans=TOLERANS, uygun_yapilandirma_sayisi=int(len(uygun)))
    ESIK_DOSYASI.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(sonuc, indent=2, ensure_ascii=False))

    alts, bants = e["alt_esik_tarama_dB"], e["bant_tarama_dB"]
    fig, eksen = yeni_sekil(7.4, 3.4, ncols=2)
    for ax, olcut, baslik, renk in [(eksen[0], "OP", "Kesinti olasılığı (OP)", "Blues"),
                                     (eksen[1], "gecis_per_s", "Saniyedeki hat değişimi", "Oranges")]:
        M = cift.pivot(index="bant_dB", columns="alt_dB", values=olcut).loc[bants, alts].values
        im = ax.imshow(M, cmap=renk, aspect="auto", origin="lower")
        ax.set_xticks(range(len(alts)), [f"{a:g}" for a in alts])
        ax.set_yticks(range(len(bants)), [f"{b:g}" for b in bants])
        ax.set(xlabel="Alt eşik (dB)", ylabel="Histerezis bandı (dB)", title=baslik)
        ax.grid(False)
        fig.colorbar(im, ax=ax, shrink=0.85)
        i, j = bants.index(secilen.bant_dB), alts.index(secilen.alt_dB)
        ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, ec=YAZI, lw=2))
    kaydet(fig, CIKTI / "T2_histerezis_isi_haritasi.png",
           "Çerçeve: önceden belirlenen kurala göre seçilen yapılandırma. "
           "Ortalama: açık hava (1 ve 2 km katman) + pus (1 km), ayar seed'i 1. Model sonucu.")

    s = cift[cift.alt_dB == secilen.alt_dB].sort_values("bant_dB")
    fig, (a1, a2) = yeni_sekil(7.0, 3.0, ncols=2)
    a1.plot(s.bant_dB, s.gecis_per_s, marker="o", color="#f47230")
    a1.axhline(en_iyi_tek.gecis_per_s, color="#00b894", ls="--", lw=1.5)
    a1.text(s.bant_dB.max(), en_iyi_tek.gecis_per_s, " tek eşik", va="center", color=YAZI, fontsize=8)
    a1.set(xlabel="Histerezis bandı (dB)", ylabel="Hat değişimi / s",
           title=f"Hat değişimi (alt eşik {secilen.alt_dB:g} dB)")
    a2.plot(s.bant_dB, s.OP, marker="o", color="#257de0")
    a2.axhline(en_iyi_tek.OP, color="#00b894", ls="--", lw=1.5)
    a2.text(s.bant_dB.max(), en_iyi_tek.OP, " tek eşik", va="center", color=YAZI, fontsize=8)
    a2.set(xlabel="Histerezis bandı (dB)", ylabel="OP", title="Kesinti olasılığı")
    kaydet(fig, CIKTI / "T2_bant_etkisi.png")


if __name__ == "__main__":
    main()
