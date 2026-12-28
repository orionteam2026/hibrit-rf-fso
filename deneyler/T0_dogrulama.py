import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mpmath as mp
import numpy as np
import pandas as pd

from src.ayarlar import ayar_oku, lin2db, SONUC_KLASORU
from src.butce import butce_ozeti
from src.kanal import Kanal
from src.saldiri import karistirma_uygula
from src.grafik import yeni_sekil, kaydet, RENK, IKINCIL

mp.mp.dps = 30
CIKTI = SONUC_KLASORU / "T0"


def fso_cdf_bithas(g, k):
    z2, a, bt, b = k.zeta ** 2, k.alfa, k.beta, k.b
    D = a * bt * k.kap
    A = z2 * b ** (a + bt - 2) / ((2 * mp.pi) ** (b - 1) * mp.gamma(a) * mp.gamma(bt))
    x = D ** b * g / (b ** (2 * b) * k.ortF)
    ust = [[1], [(z2 + i) / b for i in range(1, b + 1)]]
    alt = [[(z2 + i) / b for i in range(b)] + [(a + i) / b for i in range(b)]
           + [(bt + i) / b for i in range(b)], [0]]
    return float(A * mp.meijerg(ust, alt, x))


def rf_cdf_bithas(g, k, r):
    m1, m2, a1, a2 = r["m1"], r["m2"], r["a1"], r["a2"]
    S1 = 1 / (mp.gamma(m1) * mp.gamma(m2) * mp.gamma(a1) * mp.gamma(a2))
    x = m1 * m2 * g / k.olcekR
    if abs(x - 1) < 1e-6:
        x *= 1 + 1e-6
    return float(mp.re(S1 * mp.meijerg([[1 - a2, 1 - a1, 1], []], [[m1, m2], [0]], x)))


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    satirlar = []

    b = butce_ozeti(ayar)
    butce = pd.DataFrame([
        ("Eğik mesafe (km)", b["egik_mesafe_km"], "Bithas2024"),
        ("Rytov varyansı", b["rytov"], "Bithas2024 Denk. 10"),
        ("Fried parametresi r (m)", b["fried_r_m"], "Bithas2024 Denk. 12"),
        ("Alıcıda huzme yarıçapı W (m)", b["W_m"], "Bithas2024"),
        ("Gamma-Gamma alfa", b["alfa"], "Bithas2024 Denk. 8"),
        ("Gamma-Gamma beta", b["beta"], "Bithas2024 Denk. 9"),
        ("Parıltı indeksi", b["parilti_indeksi"], "1/a + 1/b + 1/(ab)"),
        ("FSO serbest uzay kaybı (dB)", b["fso"]["Ff_dB"], "Bithas2024 Denk. 6"),
        ("Açıklık kazancı A0 (dB)", b["fso"]["A0_dB"], "Yahia2021, Shah2021"),
        ("Açık hava kaybı (dB)", b["fso"]["hava_kaybi_dB"], "Li2024 Tablo 4"),
        ("FSO ortalama SNR, açık hava (dB)", b["fso"]["ortalama_snr_dB"], "Bithas2024 Denk. 6, b=2"),
        ("RF yol kaybı (dB)", b["rf"]["yol_kaybi_dB"], "Bithas2024 Tablo 1"),
        ("RF ölçek SNR (dB)", b["rf"]["ortalama_snr_dB"], "Bithas2024 Tablo 1"),
        ("RF bant genişliği (MHz)", b["rf_bant_MHz"], "N0 = -174 + 10log10(B)"),
    ], columns=["kalem", "deger", "kaynak"])
    butce.to_csv(CIKTI / "T0_butce.csv", index=False, encoding="utf-8-sig")
    print(butce.round(4).to_string(index=False))

    k = Kanal(ayar, "acik", tohum=1, uyum_suresi_ms=1e-9, n=400_000)
    izgaraF = np.linspace(-2, 20, 23)
    izgaraR = np.linspace(5, 35, 31)
    cdfF_sim = [np.mean(k.gF < 10 ** (x / 10)) for x in izgaraF]
    cdfF_teo = [fso_cdf_bithas(10 ** (x / 10), k) for x in izgaraF]
    cdfR_sim = [np.mean(k.gR < 10 ** (x / 10)) for x in izgaraR]
    cdfR_teo = [rf_cdf_bithas(10 ** (x / 10), k, ayar["rf"]) for x in izgaraR]
    hataF = float(np.max(np.abs(np.subtract(cdfF_sim, cdfF_teo))))
    hataR = float(np.max(np.abs(np.subtract(cdfR_sim, cdfR_teo))))
    satirlar += [("FSO CDF - Bithas Denk. 5, en büyük fark", hataF, hataF < 0.01),
                 ("RF CDF - Bithas Denk. 15, en büyük fark", hataR, hataR < 0.01)]

    ks = Kanal(ayar, "acik", tohum=1, uyum_suresi_ms=1e-9, n=400_000,
               turb_override=ayar["stres_testi"]["guclu_turbulans"])
    hataS = float(np.max([abs(np.mean(ks.gF < 10 ** (x / 10)) - fso_cdf_bithas(10 ** (x / 10), ks))
                          for x in izgaraF]))
    satirlar.append(("FSO CDF, güçlü türbülans, en büyük fark", hataS, hataS < 0.01))

    kz = Kanal(ayar, "acik", tohum=1, n=400_000)
    hataZ = float(np.max([abs(np.mean(kz.gF < 10 ** (x / 10)) - fso_cdf_bithas(10 ** (x / 10), kz))
                          for x in izgaraF]))
    z = kz.z["Fa"]
    rho_olc = float(np.corrcoef(z[:-1], z[1:])[0, 1])
    satirlar += [("İlişkili örneklerde FSO CDF farkı", hataZ, hataZ < 0.01),
                 (f"Ardışık korelasyon (beklenen {kz.rho_zaman:.4f})", rho_olc,
                  abs(rho_olc - kz.rho_zaman) < 0.005)]

    jam = karistirma_uygula(kz, ayar, aktif=False)
    pfa = float(jam["bayrak"].mean())
    hedef = ayar["karistirma"]["yanlis_alarm"]
    satirlar.append((f"Dedektör yanlış alarm (hedef {hedef})", pfa, abs(pfa - hedef) < 0.002))

    tablo = pd.DataFrame(satirlar, columns=["test", "deger", "gecti"])
    tablo.to_csv(CIKTI / "T0_testler.csv", index=False, encoding="utf-8-sig")
    print()
    print(tablo.to_string(index=False))

    fig, (a1, a2) = yeni_sekil(7.0, 3.2, ncols=2)
    a1.plot(izgaraF, cdfF_teo, color=IKINCIL, lw=2, label="Bithas2024 Denk. 5")
    a1.plot(izgaraF, cdfF_sim, ls="none", marker="o", ms=5, color=RENK["sadece_fso"], label="Simülasyon")
    a1.set(title="FSO SNR dağılımı (açık hava)", xlabel="SNR (dB)", ylabel="CDF")
    a2.plot(izgaraR, cdfR_teo, color=IKINCIL, lw=2, label="Bithas2024 Denk. 15")
    a2.plot(izgaraR, cdfR_sim, ls="none", marker="s", ms=5, color=RENK["sadece_rf"], label="Simülasyon")
    a2.set(title="RF SNR dağılımı", xlabel="SNR (dB)")
    a1.legend(loc="upper left", fontsize=8)
    a2.legend(loc="upper left", fontsize=8)
    kaydet(fig, CIKTI / "T0_cdf_dogrulama.png",
           "Çizgi: kaynaktaki kapalı formül. Nokta: 400.000 bağımsız simülasyon örneği.")

    if not tablo["gecti"].all():
        print("\nUYARI: en az bir dogrulama testi gecmedi!")
        sys.exit(1)
    print("\nTum dogrulama testleri gecti.")


if __name__ == "__main__":
    main()
