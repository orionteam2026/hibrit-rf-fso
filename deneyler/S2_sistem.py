import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.sistem import HatTablosu, senaryo, POLITIKALAR, POLITIKA_ADI
from src.grafik import yeni_sekil, kaydet, plt

CIKTI = SONUC_KLASORU / "S2"
_AYAR = _TABLO = None


def _baslat():
    global _AYAR, _TABLO
    _AYAR = ayar_oku()
    _TABLO = HatTablosu(pd.read_csv(SONUC_KLASORU / "S1" / "S1_hat_tablosu.csv"))


def _is(arg):
    deney, degisiklik, tohum = arg
    satir = senaryo(_AYAR, _TABLO, tohum, **degisiklik)
    for r in satir:
        r["deney"] = deney
    return satir


def isleri_hazirla(ayar):
    s = ayar["sistem"]
    tohumlar = s["tohumlar"]
    isler = []
    for L in s["yuk"]["buyuk_tarama_TB_gun"]:
        for K in s["hava"]["sure_carpani_tarama"]:
            for t in tohumlar:
                isler.append(("tarama", dict(buyuk_TB_gun=L, sure_carpani=K), t))
    taban = s["yuk"]["kritik_kbps"], s["hizalama"]["sure_s"], s["gecis"]["sure_dk"], \
        s["tahmin"]["dogruluk"], s["hizalama"]["mod_gecis_kesintisi_s"], s["saldiri"]["JNR_dB"], \
        ayar["dinleme"]["gizlilik_payi_eps"], s["bilgi"]["algilama_gecikmesi_s"]
    tarama = {
        "kritik_kbps": s["yuk"]["kritik_tarama_kbps"],
        "hizalama_s": s["hizalama"]["sure_tarama_s"],
        "gecis_dk": s["gecis"]["sure_tarama_dk"],
        "tahmin_dogrulugu": s["tahmin"]["dogruluk_tarama"],
        "mod_gecis_s": s["hizalama"]["mod_gecis_tarama_s"],
        "JNR_dB": [10, 20],
        "gizlilik_eps": ayar["dinleme"]["gizlilik_payi_tarama"],
        "algilama_gecikmesi_s": s["bilgi"]["algilama_gecikmesi_tarama_s"],
    }
    for (ad, degerler), tb in zip(tarama.items(), taban):
        for v in degerler:
            if v == tb:
                continue
            for t in tohumlar:
                isler.append((f"duyarlilik:{ad}", {ad: v}, t))
    return isler


def ozet(df, grup):
    from scipy.stats import t as tdag
    olc = ["B_teslim_TB_gun", "B_teslim_orani", "B_ort_gecikme_saat", "B_son_birikim_TB",
           "A_ort_gecikme_dk", "A_maks_gecikme_dk", "A_acikta_orani", "RF_saldiri_aninda",
           "lazer_hizali_orani", "mod_gecis_gun", "edinim_gun", "ort_kesinti", "ort_hiz_Gbps",
           "A_teslim_orani", "A_zorunlu_orani", "A_acikta_zorunlu_payi"]
    g = df.groupby(grup, dropna=False, sort=False)[olc]
    o, sd, n = g.mean(), g.std(ddof=1), g.count()
    yari = sd * tdag.ppf(0.975, n - 1) / np.sqrt(n)
    for c in olc:
        o[c + "_gA95"] = yari[c]
    return o.reset_index()


RENK = {"sadece_rf": "#f47230", "sadece_fso_sakla": "#257de0", "hava_duyarli": "#8f6ad8",
        "tek_esik": "#00b894", "cift_esik": "#f2a600", "cift_esik_oncelikli": "#b35a00", "onerilen": "#008a17",
        "onerilen_tahminsiz": "#7a7a7a", "onerilen_siniflamasiz": "#3d3d3d"}
ISARET = {"sadece_rf": "s", "sadece_fso_sakla": "o", "hava_duyarli": "X", "tek_esik": "^",
          "cift_esik": "D", "cift_esik_oncelikli": "d", "onerilen": "P", "onerilen_tahminsiz": "v", "onerilen_siniflamasiz": "<"}


def nokta(ax, alt, kat, sira, olcut, etiket, log=False, politikalar=POLITIKALAR):
    w = 0.84 / len(politikalar)
    for i, pol in enumerate(politikalar):
        a = alt[alt.politika == pol].set_index(kat).reindex(sira)
        x = np.arange(len(sira)) - 0.42 + w * (i + 0.5)
        ax.errorbar(x, a[olcut], yerr=a[olcut + "_gA95"], fmt=ISARET[pol], ms=5.5, color=RENK[pol],
                    elinewidth=1, capsize=0, label=POLITIKA_ADI[pol])
    ax.set_xticks(range(len(sira)), etiket)
    if log:
        ax.set_yscale("log")


def grafikler(oz_t, oz_d):
    yukler = sorted(oz_t.buyuk_TB_gun.unique())
    sureler = sorted(oz_t.sure_carpani.unique())
    yet = [f"{y:g} TB/gün" for y in yukler]

    alt = oz_t[oz_t.sure_carpani == 1.0]
    fig, (a1, a2) = yeni_sekil(8.0, 3.4, ncols=2)
    nokta(a1, alt, "buyuk_TB_gun", yukler, "B_teslim_orani", yet)
    a1.set(title="Büyük veri teslim oranı", ylabel="Teslim edilen / üretilen")
    nokta(a2, alt, "buyuk_TB_gun", yukler, "B_ort_gecikme_saat", yet, log=True)
    a2.set(title="Büyük veri ortalama gecikmesi", ylabel="Saat (log)")
    fig.tight_layout(w_pad=2)
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=7.5)
    kaydet(fig, CIKTI / "S2_buyuk_veri_yuk.png",
           "Hava süreleri kaynaktaki gibi (çarpan 1). 0,1 TB/gün: DGS; 1 TB/gün: Landsat, Sentinel-2; "
           "4,8 TB/gün: TBIRD tek geçiş. 7 gün, 20 seed, %95 GA. Model sonucu.")

    alt = oz_t[oz_t.buyuk_TB_gun == 1.0]
    set_ = [f"×{d:g}" for d in sureler]
    fig, (a1, a2) = yeni_sekil(8.0, 3.4, ncols=2)
    nokta(a1, alt, "sure_carpani", sureler, "A_ort_gecikme_dk", set_, log=True)
    a1.set(title="Kritik veri ortalama gecikmesi", ylabel="Dakika (log)",
           xlabel="Hava olay sürelerinin çarpanı")
    nokta(a2, alt, "sure_carpani", sureler, "A_acikta_orani", set_)
    a2.set(title="Kritik verinin güvensiz anda giden payı", ylabel="Oran",
           xlabel="Hava olay sürelerinin çarpanı")
    fig.tight_layout(w_pad=2)
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=7.5)
    kaydet(fig, CIKTI / "S2_kritik_veri.png",
           "Büyük veri 1 TB/gün, kritik veri 64 kbit/s (Sentinel-1 TC), azami bekleme 10 dk (VARSAYIM). "
           "Çarpan 1: sis ~7 sa (Zagreb), yağmur dakikalar (Goldhirsh). 20 seed, %95 GA. Model sonucu.")

    secili = ["cift_esik", "cift_esik_oncelikli", "onerilen", "onerilen_tahminsiz", "onerilen_siniflamasiz"]
    fig, (a1, a2) = yeni_sekil(8.0, 3.2, ncols=2)
    for pol in secili:
        a = oz_d[(oz_d.politika == pol) & (oz_d.degisken == "tahmin_dogrulugu")].sort_values("deger")
        a1.errorbar(a.deger, a.A_maks_gecikme_dk, yerr=a.A_maks_gecikme_dk_gA95, marker=ISARET[pol],
                    color=RENK[pol], label=POLITIKA_ADI[pol], capsize=0, elinewidth=1)
        b = oz_d[(oz_d.politika == pol) & (oz_d.degisken == "hizalama_s")].sort_values("deger")
        a2.errorbar(b.deger, b.lazer_hizali_orani, yerr=b.lazer_hizali_orani_gA95,
                    marker=ISARET[pol], color=RENK[pol], capsize=0, elinewidth=1)
    a1.set(title="Tahmin doğruluğu → kritik veri en uzun gecikme", xlabel="Tahmin doğruluğu",
           ylabel="Dakika")
    a1.set_yscale("log")
    a2.set(title="Hizalama süresi → lazerin hizalı olduğu zaman", xlabel="Hizalama süresi (s)",
           ylabel="Oran")
    a2.set_xscale("log")
    fig.tight_layout(w_pad=2)
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=7.5)
    kaydet(fig, CIKTI / "S2_tahmin_hizalama.png",
           "Temel senaryo: 1 TB/gün, çarpan 1. Tahmin %79: Phuchortham & Sabit 2025; "
           "hizalama: 0,9 s SubSecond, 20 s TBIRD, 50 s Gerard, 100 s LLGT. Sağdaki geniş aralıklar seed'ler arası hava farkından gelir; politikalar "
           "aynı hava gerçekleşmesini gördüğü için aralarındaki fark yine de anlamlıdır. Model sonucu.")


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    isler = isleri_hazirla(ayar)
    print(f"{len(isler)} senaryo x {len(POLITIKALAR)} politika", flush=True)
    satirlar = []
    with Pool(2, initializer=_baslat) as havuz:
        for i, s in enumerate(havuz.imap(_is, isler, chunksize=2), 1):
            satirlar += s
            if i % 20 == 0:
                print(f"  {i}/{len(isler)}", flush=True)
    df = pd.DataFrame(satirlar)
    df.to_csv(CIKTI / "S2_ham.csv", index=False, encoding="utf-8-sig")

    t = df[df.deney == "tarama"]
    oz_t = ozet(t, ["buyuk_TB_gun", "sure_carpani", "politika", "politika_adi"])
    oz_t.to_csv(CIKTI / "S2_tarama_ozet.csv", index=False, encoding="utf-8-sig")

    d = df[df.deney.str.startswith("duyarlilik")].copy()
    d["degisken"] = d.deney.str.split(":").str[1]
    d["deger"] = [r[r.degisken] for _, r in d.iterrows()]
    s = ayar["sistem"]
    taban = t[(t.buyuk_TB_gun == s["yuk"]["buyuk_TB_gun"]) & (t.sure_carpani == s["hava"]["sure_carpani"])]
    tabanlar = {"kritik_kbps": s["yuk"]["kritik_kbps"], "hizalama_s": s["hizalama"]["sure_s"],
                "gecis_dk": s["gecis"]["sure_dk"], "tahmin_dogrulugu": s["tahmin"]["dogruluk"],
                "mod_gecis_s": s["hizalama"]["mod_gecis_kesintisi_s"], "JNR_dB": s["saldiri"]["JNR_dB"],
                "gizlilik_eps": ayar["dinleme"]["gizlilik_payi_eps"],
                "algilama_gecikmesi_s": s["bilgi"]["algilama_gecikmesi_s"]}
    ek = [taban.assign(degisken=k, deger=v) for k, v in tabanlar.items()]
    d = pd.concat([d] + ek, ignore_index=True)
    oz_d = ozet(d, ["degisken", "deger", "politika", "politika_adi"])
    oz_d.to_csv(CIKTI / "S2_duyarlilik_ozet.csv", index=False, encoding="utf-8-sig")

    goster = oz_t[(oz_t.buyuk_TB_gun == 1.0) & (oz_t.sure_carpani == 1.0)]
    print(goster[["politika", "B_teslim_orani", "B_ort_gecikme_saat", "A_ort_gecikme_dk",
                  "A_maks_gecikme_dk", "A_acikta_orani", "RF_saldiri_aninda", "mod_gecis_gun"]]
          .round(4).to_string(index=False))
    grafikler(oz_t, oz_d)


if __name__ == "__main__":
    main()
