import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.ayarlar import SONUC_KLASORU
from src.kurallar import KURAL_ADLARI

S = SONUC_KLASORU


def gA(r, o, basamak=4, olcek=1.0):
    d = r[o] * olcek
    h = r.get(o + "_gA95")
    if h is None or pd.isna(h):
        return f"{d:.{basamak}f}"
    return f"{d:.{basamak}f} ± {h * olcek:.{basamak}f}"


def tablo(df, sutunlar, basliklar):
    satir = ["| " + " | ".join(basliklar) + " |", "|" + "---|" * len(basliklar)]
    for _, r in df.iterrows():
        satir.append("| " + " | ".join(f(r) for f in sutunlar) + " |")
    return "\n".join(satir)


def main():
    md = ["# Ana sonuçlar (otomatik üretildi)",
          "",
          "Bütün değerler Monte Carlo simülasyonunun sonucudur, gerçek ölçüm değildir. "
          "Biçim: ortalama ± %95 güven aralığı (5 doğrulama seed'i: 2-6). "
          "Eşikler yalnızca ayar seed'iyle (1) seçilmiştir.", ""]

    b = pd.read_csv(S / "T0" / "T0_butce.csv")
    md += ["## 1. Bağlantı bütçesi (T0)", "",
           tablo(b, [lambda r: r.kalem, lambda r: f"{r.deger:.4g}", lambda r: r.kaynak],
                 ["Kalem", "Değer", "Kaynak"]), ""]
    t = pd.read_csv(S / "T0" / "T0_testler.csv")
    md += ["## 2. Model doğrulama (T0)", "",
           tablo(t, [lambda r: r.test, lambda r: f"{r.deger:.6f}",
                     lambda r: "geçti" if r.gecti else "GEÇMEDİ"], ["Test", "Değer", "Sonuç"]), ""]

    e = json.loads((S / "secilen_esikler.json").read_text(encoding="utf-8"))
    md += ["## 3. Seçilen eşikler (T2)", "",
           f"- Tek eşik: **{e['tek_dB']:g} dB**",
           f"- Çift eşik: alt **{e['alt_dB']:g} dB**, üst **{e['ust_dB']:g} dB**",
           f"- Seçim kuralı: OP ≤ {e['kural_tolerans']:.2f} × (en iyi tek eşik OP) koşulunu sağlayanlar "
           f"arasında en düşük anahtarlama oranı. Uygun yapılandırma sayısı: {e['uygun_yapilandirma_sayisi']}.",
           ""]

    h = pd.read_csv(S / "T1" / "T1_ozet.csv")
    for harf, (hava, ad) in zip("ab", [("acik", "Açık hava"), ("pus", "Pus")]):
        alt = h[(h.katman_km == 1.0) & (h.hava == hava)]
        md += [f"## 4{harf}. {ad}, karıştırma yok (T1, katman 1 km, FSO ort. SNR "
               f"{alt.FSO_ort_snr_dB.iloc[0]:.1f} dB)", "",
               tablo(alt, [lambda r: KURAL_ADLARI[r.kural], lambda r: gA(r, "OP"),
                           lambda r: gA(r, "gecis_per_s", 0), lambda r: gA(r, "veri_hizi_Mbps", 0),
                           lambda r: gA(r, "SOP")],
                     ["Kural", "OP", "Hat değişimi / s", "Veri hızı (Mbit/s)", "SOP (Rs = 1,587)"]), ""]

    k = pd.read_csv(S / "T3" / "T3_ozet.csv")
    for harf, jnr in zip("ab", (10, 20)):
        alt = k[(k.hava == "pus") & (k.JNR_dB == jnr)]
        md += [f"## 5{harf}. Pus + RF karıştırma, JNR {jnr} dB (T3)", "",
               tablo(alt, [lambda r: KURAL_ADLARI[r.kural], lambda r: gA(r, "RF_karistirmada"),
                           lambda r: gA(r, "OP"), lambda r: gA(r, "SinifA_guvenli_Rs1.587")],
                     ["Kural", "Saldırı anında RF kullanımı", "OP", "Sınıf-A güvenli iletim"]), ""]
    d = pd.read_csv(S / "T3" / "T3_dedektor.csv")
    d = d[d.hava == "pus"]
    md += ["## 6. Karıştırma dedektörü (T3)", "",
           tablo(d, [lambda r: f"{r.JNR_dB:g}", lambda r: f"{r.Pd:.3f}", lambda r: f"{r.Pfa:.4f}"],
                 ["JNR (dB)", "Algılama oranı Pd", "Yanlış alarm Pfa"]), ""]

    c = pd.read_csv(S / "T6" / "T6_ozet.csv")
    alt = c[c.gecikme_ms == 0.0]
    md += ["## 7. Kusurlu kanal bilgisi, pus (T6, gecikme 0)", "",
           tablo(alt, [lambda r: f"{r.rho:g}", lambda r: KURAL_ADLARI[r.kural], lambda r: gA(r, "OP"),
                       lambda r: gA(r, "gecis_per_s", 0)],
                 ["ρ", "Kural", "OP", "Hat değişimi / s"]), ""]

    g = pd.read_csv(S / "T7" / "T7_gecis_kaybi.csv")
    alt = g[g.hava == "pus"]
    md += ["## 8. Hat değişiminin bedeli, pus (T7)", "",
           tablo(alt, [lambda r: f"{r.gecis_kaybi_ms:g}", lambda r: KURAL_ADLARI[r.kural],
                       lambda r: gA(r, "OP"), lambda r: gA(r, "veri_hizi_Mbps", 0)],
                 ["Geçiş kaybı (ms)", "Kural", "OP", "Veri hızı (Mbit/s)"]), ""]
    s = pd.read_csv(S / "T7" / "T7_guclu_turbulans.csv")
    md += ["## 9. Güçlü türbülans stres testi, açık hava (T7)", "",
           tablo(s, [lambda r: KURAL_ADLARI[r.kural], lambda r: gA(r, "OP"),
                     lambda r: gA(r, "gecis_per_s", 0), lambda r: gA(r, "SOP")],
                 ["Kural", "OP", "Hat değişimi / s", "SOP"]), ""]

    if (S / "S2" / "S2_tarama_ozet.csv").exists():
        from src.sistem import POLITIKA_ADI
        z = pd.read_csv(S / "S2" / "S2_tarama_ozet.csv")
        for no, (L, D) in enumerate([(1.0, 1.0), (4.8, 1.0), (1.0, 0.25)]):
            alt = z[(z.buyuk_TB_gun == L) & (z.sure_carpani == D)]
            md += [f"## 10{'abc'[no]}. Sistem düzeyi: büyük veri {L:g} TB/gün, hava süre çarpanı ×{D:g} (S2)", "",
                   tablo(alt, [lambda r: POLITIKA_ADI[r.politika], lambda r: gA(r, "B_teslim_orani", 3),
                               lambda r: gA(r, "B_ort_gecikme_saat", 2), lambda r: gA(r, "A_ort_gecikme_dk", 1, 60),
                               lambda r: gA(r, "A_maks_gecikme_dk", 1, 60), lambda r: gA(r, "A_acikta_orani", 4),
                               lambda r: gA(r, "RF_saldiri_aninda", 3)],
                         ["Politika", "Büyük veri teslim", "Büyük veri gecikme (sa)",
                          "Kritik veri ort. gecikme (s)", "Kritik veri en uzun (s)",
                          "Kritik veri güvensiz pay", "Saldırıda RF kullanımı"]), ""]
        d = pd.read_csv(S / "S2" / "S2_duyarlilik_ozet.csv")
        alt = d[d.politika == "onerilen"].sort_values(["degisken", "deger"])
        md += ["## 11. Sistem düzeyi duyarlılık, önerilen politika (S2, temel: 1 TB/gün, hava süre çarpanı ×1)", "",
               tablo(alt, [lambda r: r.degisken, lambda r: f"{r.deger:g}",
                           lambda r: gA(r, "B_teslim_orani", 3), lambda r: gA(r, "A_ort_gecikme_dk", 1, 60),
                           lambda r: gA(r, "A_maks_gecikme_dk", 1, 60), lambda r: gA(r, "A_acikta_orani", 4),
                           lambda r: gA(r, "lazer_hizali_orani", 3)],
                     ["Değişken", "Değer", "Büyük veri teslim", "Kritik ort. gecikme (s)",
                      "Kritik en uzun (s)", "Kritik güvensiz pay", "Lazer hizalı oran"]), ""]

    if (S / "T8" / "T8_kabul.csv").exists():
        from src.ayarlar import ayar_oku
        e0 = ayar_oku()["dinleme"]["gizlilik_payi_eps"]
        k8 = pd.read_csv(S / "T8" / "T8_kabul.csv")
        alt = k8[(k8.eps == e0) & k8.kural.isin(["sadece_rf", "cift_esik_kf_mrc"])]
        md += [f"## 12. Kritik veri için kabul edilen anlar, gizlilik payı ε = {e0:g} (T8)", "",
               "K: kabul edilen anlar (ölçülen SNR kesinti ve gizlilik eşiğinin üstünde, algılanan saldırı "
               "altında RF yok). K_risk: bu anlardaki gerçek güvensizlik payı. D_risk: kabul edilmeyen "
               "kesintisiz zamanın güvensizlik payı.", "",
               tablo(alt, [lambda r: r.saldiri, lambda r: r.hava, lambda r: KURAL_ADLARI[r.kural],
                           lambda r: gA(r, "K_oran", 3), lambda r: gA(r, "K_hiz_Mbps", 0),
                           lambda r: gA(r, "K_risk", 4), lambda r: gA(r, "D_risk", 3),
                           lambda r: f"{r.esik_FSO_dB:.1f} / {r.esik_RF_dB:.1f} / {r.esik_MRC_dB:.1f}"],
                     ["Saldırı", "Hava", "Kural", "Kabul edilen zaman payı", "Bu anlarda hız (Mbit/s)",
                      "K_risk", "D_risk", "Gizlilik eşiği FSO / RF / MRC (dB)"]), ""]
        alt = k8[(k8.hava == "acik") & (k8.saldiri == "yok") & (k8.kural == "cift_esik_kf_mrc")]
        md += ["## 13. Gizlilik payının etkisi, açık hava, çift eşik + KF + MRC (T8)", "",
               tablo(alt, [lambda r: f"{r.eps:g}", lambda r: gA(r, "K_oran", 3), lambda r: gA(r, "K_hiz_Mbps", 0),
                           lambda r: gA(r, "K_risk", 4)],
                     ["ε", "Kabul edilen zaman payı", "Bu anlarda hız (Mbit/s)", "K_risk"]), ""]
        sk = pd.read_csv(S / "T8" / "T8_saniye_karari.csv")
        md += ["## 14. Saniye ölçeğinde saldırı kararı (T8)", "",
               tablo(sk, [lambda r: r.durum, lambda r: "—" if pd.isna(r.JNR_dB) else f"{r.JNR_dB:g}",
                          lambda r: f"{r.saldiri_sayilan_saniye:.4f}", lambda r: f"{r.saniye_sayisi:.0f}"],
                     ["Durum", "JNR (dB)", "Saldırı sayılan saniyelerin payı", "Saniye sayısı"]), ""]
        o8 = pd.read_csv(S / "T8" / "T8_olcum.csv")
        alt = o8[o8.eps == e0]
        md += ["## 15. Kusurlu ve gecikmeli ölçümde kabul edilen anların gerçek güvensizliği (T8)", "",
               tablo(alt, [lambda r: f"{r.rho:g}", lambda r: f"{r.gecikme_ms:g}", lambda r: r.hava,
                           lambda r: gA(r, "K_oran", 3), lambda r: gA(r, "K_risk", 4)],
                     ["ρ", "Gecikme (ms)", "Hava", "Kabul edilen zaman payı", "K_risk"]), ""]

    if (S / "S3" / "S3_ozet.csv").exists():
        m = pd.read_csv(S / "S3" / "S3_ozet.csv")
        md += ["## 16. Görev modları ve bekleme süresi ödünleşimi (S3)", "",
               tablo(m, [lambda r: r.deney, lambda r: str(r.etiket), lambda r: r.politika,
                         lambda r: gA(r, "A_acikta_orani", 4), lambda r: gA(r, "A_maks_gecikme_dk", 2),
                         lambda r: gA(r, "AoI_fark_ort_s", 2), lambda r: gA(r, "Eb_pJ", 1),
                         lambda r: gA(r, "ort_kesinti", 4)],
                     ["Deney", "Etiket / W (s)", "Politika", "Güvensiz pay", "En uzun bekleme (dk)",
                      "Eklenen bilgi yaşı (s)", "Enerji (pJ/bit)", "Kesinti"]), ""]

    if (S / "S4" / "S4_tablo_duyarliligi.csv").exists():
        t4 = pd.read_csv(S / "S4" / "S4_tablo_duyarliligi.csv")
        md += ["## 17. Hat tablosunun örnekleme belirsizliği (S4: seed 2–4 ve 5–7 tabloları)", "",
               tablo(t4, [lambda r: r.politika, lambda r: r.olcut, lambda r: f"{r.tablo_seed2_4:.5g}",
                          lambda r: f"{r.tablo_seed5_7:.5g}", lambda r: f"{r.goreli_fark:+.4f}"],
                     ["Politika", "Ölçüt", "Tablo 2–4", "Tablo 5–7", "Göreli fark"]), ""]
    if (S / "S5" / "S5_ozet.csv").exists():
        t5 = pd.read_csv(S / "S5" / "S5_ozet.csv")
        md += ["## 18. Güvensiz payın zaman ya da veri miktarıyla ağırlıklandırılması (S5)", "",
               tablo(t5, [lambda r: r.politika, lambda r: r.agirlik, lambda r: gA(r, "A_acikta_orani", 4),
                          lambda r: gA(r, "A_maks_gecikme_dk", 2)],
                     ["Politika", "Ağırlık", "Güvensiz pay", "En uzun bekleme (dk)"]), ""]
    if (S / "S6" / "S6_planlayici_esigi.csv").exists():
        t6 = pd.read_csv(S / "S6" / "S6_planlayici_esigi.csv")
        md += ["## 19. Planlayıcının asgari kullanım süresi (S6, önerilen)", "",
               tablo(t6, [lambda r: f"{r.asgari_pencere_s:g}", lambda r: gA(r, "A_acikta_orani", 4),
                          lambda r: gA(r, "A_maks_gecikme_dk", 2), lambda r: gA(r, "mod_gecis_gun", 2),
                          lambda r: gA(r, "lazer_hizali_orani", 4)],
                     ["Asgari kullanım (s)", "Güvensiz pay", "En uzun bekleme (dk)", "Mod değişimi / gün",
                      "Lazer hizalı oran"]), ""]
    if (S / "S7" / "S7_ozet.csv").exists():
        t7 = pd.read_csv(S / "S7" / "S7_ozet.csv")
        md += ["## 20. Trafik yönlendiricinin bilgi modeli (S7, temel senaryo)", "",
               tablo(t7, [lambda r: f"{r.W_s:g}", lambda r: r.bilgi_modeli, lambda r: r.politika,
                          lambda r: gA(r, "A_acikta_orani", 4), lambda r: gA(r, "A_maks_gecikme_dk", 2),
                          lambda r: gA(r, "A_zorunlu_orani", 4)],
                     ["W (s)", "Bilgi modeli", "Politika", "Güvensiz pay", "En uzun bekleme (dk)",
                      "Zorunlu gönderim payı"]), ""]

    if (S / "S8" / "S8_ozet.csv").exists():
        from src.sistem import POLITIKA_ADI
        t8 = pd.read_csv(S / "S8" / "S8_ozet.csv")
        md += ["## 21. Ölçüm gecikmesinin etkisi (S8, temel senaryo)", "",
               tablo(t8, [lambda r: f"{r.olcum_gecikmesi_ms:g}", lambda r: POLITIKA_ADI[r.politika],
                          lambda r: gA(r, "A_acikta_orani", 4), lambda r: gA(r, "A_maks_gecikme_dk", 2),
                          lambda r: gA(r, "ort_kesinti", 4), lambda r: gA(r, "B_teslim_orani", 4)],
                     ["Ölçüm gecikmesi (ms)", "Politika", "Güvensiz pay", "En uzun bekleme (dk)", "Kesinti",
                      "Büyük veri teslim"]), ""]

    (S / "ANA_SONUCLAR.md").write_text("\n".join(md), encoding="utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    print("\n".join(md))


if __name__ == "__main__":
    main()
