import numpy as np

from .ayarlar import db2lin
from .butce import rf_bant_genisligi


def etkin_snr(s, gF, gR, eF, eR, isbirlikli=True):
    g = np.where(s == 0, gF, np.where(s == 1, gR, gF + gR))
    e_mrc = (eF + eR) if isbirlikli else np.maximum(eF, eR)
    e = np.where(s == 0, eF, np.where(s == 1, eR, e_mrc))
    return g, e


def gecis_cezasi(s, g, adim):
    if adim <= 0:
        return g
    g = g.copy()
    degisim = np.flatnonzero(s[1:] != s[:-1]) + 1
    for i in degisim:
        g[i:i + adim] = 0.0
    return g


def olc(s, kanal, jam, ayar, Rs_listesi=None):
    esik = db2lin(ayar["esikler"]["kesinti_dB"])
    d = ayar["dinleme"]
    Rs_listesi = Rs_listesi or [d["Rs_bit_s_Hz"]]
    g, e = etkin_snr(s, kanal.gF, jam["gR_jam"], kanal.eF, kanal.eR, d["isbirlikli"])
    g = gecis_cezasi(s, g, ayar["esikler"]["gecis_kaybi_adim"])

    n = len(s)
    degisim = int(np.count_nonzero(s[1:] != s[:-1]))
    Cs = np.maximum(0.0, np.log2(1 + g) - np.log2(1 + e))
    kesinti = g < esik

    B = np.where(s == 0, ayar["fso"]["bant_genisligi_Hz"], rf_bant_genisligi(ayar))
    hiz = np.where(kesinti, 0.0, B * np.log2(1 + g))

    acik = jam["acik"]
    rf_kullanim = np.isin(s, (1, 2))
    sonuc = dict(
        OP=float(kesinti.mean()),
        SR=degisim / n,
        gecis_per_s=degisim / (n * kanal.adim_s),
        ort_kalma_ms=1e3 * n * kanal.adim_s / (degisim + 1),
        FSO_orani=float(np.mean(s == 0)),
        RF_orani=float(np.mean(s == 1)),
        MRC_orani=float(np.mean(s == 2)),
        veri_hizi_Mbps=float(hiz.mean() / 1e6),
        RF_karistirmada=float(rf_kullanim[acik].mean()) if acik.any() else np.nan,
        Pd=float(jam["bayrak"][acik].mean()) if acik.any() else np.nan,
        Pfa=float(jam["bayrak"][~acik].mean()) if (~acik).any() else np.nan,
    )
    for Rs in Rs_listesi:
        sonuc[f"SOP_Rs{Rs:g}"] = float(np.mean(Cs < Rs))
        guvenli = (~kesinti) & (Cs >= Rs) & ~(acik & rf_kullanim)
        sonuc[f"SinifA_guvenli_Rs{Rs:g}"] = float(guvenli.mean())
    sonuc["SOP"] = sonuc[f"SOP_Rs{d['Rs_bit_s_Hz']:g}"] if d["Rs_bit_s_Hz"] in Rs_listesi \
        else sonuc[f"SOP_Rs{Rs_listesi[0]:g}"]
    Rs0 = d["Rs_bit_s_Hz"]
    guvensiz = kesinti | (Cs < Rs0) | (acik & rf_kullanim)
    sonuc.update(bilgi_olcutleri(s, kanal, jam, ayar, g, kesinti, guvensiz, hiz))
    return sonuc


def _saniye_karari(bayrak, adim_s, esik):
    n = len(bayrak)
    blok = max(1, int(round(1.0 / adim_s)))
    m = -(-n // blok)
    dolu = np.zeros(m * blok, dtype=float)
    dolu[:n] = bayrak
    pay = dolu.reshape(m, blok).sum(axis=1) / np.minimum(blok, n - np.arange(m) * blok)
    return np.repeat(pay > esik, blok)[:n]


def _dinleyici_nicelikleri(kanal, eps, isbirlikli):
    onbellek = kanal.__dict__.setdefault("_eve_q", {})
    anahtar = (float(eps), bool(isbirlikli))
    if anahtar not in onbellek:
        e_mrc = (kanal.eF + kanal.eR) if isbirlikli else np.maximum(kanal.eF, kanal.eR)
        q = 1.0 - eps
        onbellek[anahtar] = tuple(float(np.quantile(x, q)) for x in (kanal.eF, kanal.eR, e_mrc))
    return onbellek[anahtar]


def gizlilik_esigi(q, Rs):
    return 2.0 ** Rs * (1.0 + q) - 1.0


def bilgi_olcutleri(s, kanal, jam, ayar, g, kesinti, guvensiz, hiz):
    d = ayar["dinleme"]
    Rs = d["Rs_bit_s_Hz"]
    esik = db2lin(ayar["esikler"]["kesinti_dB"])
    gm, _ = etkin_snr(s, kanal.gF_kb, jam["gR_kb_jam"], kanal.eF, kanal.eR, d["isbirlikli"])
    gm = gecis_cezasi(s, gm, ayar["esikler"]["gecis_kaybi_adim"])
    rf_kullanim = np.isin(s, (1, 2))
    saldiri_saniye = _saniye_karari(jam["bayrak"], kanal.adim_s,
                                    ayar["karistirma"]["saniye_karar_esigi"])
    iletim = ~kesinti
    sonuc = {}
    E_R = hiz.mean()
    sonuc["guv_veri"] = float((hiz * ~guvensiz).mean() / E_R) if E_R > 0 else 0.0
    sonuc["saldiri_saniye_orani"] = float(saldiri_saniye.mean())
    for eps in d["gizlilik_payi_tarama"]:
        qF, qR, qM = _dinleyici_nicelikleri(kanal, eps, d["isbirlikli"])
        gg = np.where(s == 0, gizlilik_esigi(qF, Rs),
                      np.where(s == 1, gizlilik_esigi(qR, Rs), gizlilik_esigi(qM, Rs)))
        temel = (gm >= esik) & (gm >= gg)
        for ad, K in (("alg", temel & ~(saldiri_saniye & rf_kullanim)), ("algyok", temel)):
            Ki = K & iletim
            D = iletim & ~K
            e = f"_e{eps:g}_{ad}"
            sonuc["K_oran" + e] = float(K.mean())
            sonuc["K_hiz_Mbps" + e] = float((hiz * K).mean() / 1e6)
            sonuc["K_risk" + e] = float(guvensiz[Ki].mean()) if Ki.any() else 0.0
            sonuc["D_risk" + e] = float(guvensiz[D].mean()) if D.any() else 1.0
            hK, hD = (hiz * K).sum(), (hiz * D).sum()
            sonuc["K_risk_veri" + e] = float((hiz * K * guvensiz).sum() / hK) if hK > 0 else 0.0
            sonuc["D_risk_veri" + e] = float((hiz * D * guvensiz).sum() / hD) if hD > 0 else 1.0
        sonuc[f"esik_FSO_dB_e{eps:g}"] = float(10 * np.log10(gizlilik_esigi(qF, Rs)))
        sonuc[f"esik_RF_dB_e{eps:g}"] = float(10 * np.log10(gizlilik_esigi(qR, Rs)))
        sonuc[f"esik_MRC_dB_e{eps:g}"] = float(10 * np.log10(gizlilik_esigi(qM, Rs)))
    return sonuc
