import numpy as np

from .ayarlar import db2lin

KURAL_ADLARI = {
    "sadece_fso": "Sadece FSO",
    "sadece_rf": "Sadece RF",
    "tek_esik": "Tek eşik",
    "cift_esik": "Çift eşik",
    "cift_esik_kf": "Çift eşik + KF",
    "cift_esik_kf_mrc": "Çift eşik + KF + MRC",
}
KURAL_SIRASI = list(KURAL_ADLARI)


def sadece_fso(n):
    return np.zeros(n, dtype=np.int8)


def sadece_rf(n):
    return np.ones(n, dtype=np.int8)


def tek_esik(gF_kb, esik_dB):
    return (gF_kb < db2lin(esik_dB)).astype(np.int8)


def cift_esik(gF_kb, alt_dB, ust_dB):
    dus = (gF_kb < db2lin(alt_dB)).tolist()
    yuksel = (gF_kb >= db2lin(ust_dB)).tolist()
    s = np.empty(len(dus), dtype=np.int8)
    d = 0
    for t, (a, b) in enumerate(zip(dus, yuksel)):
        if d == 0 and a:
            d = 1
        elif d == 1 and b:
            d = 0
        s[t] = d
    return s


def cift_esik_kf(gF_kb, gR_kb, bayrak, alt_dB, ust_dB):
    dus = (gF_kb < db2lin(alt_dB)).tolist()
    fso_ust = (gF_kb >= db2lin(ust_dB)).tolist()
    fso_alt = (gF_kb >= db2lin(alt_dB)).tolist()
    rf_iyi = (gR_kb >= db2lin(ust_dB)).tolist()
    bay = bayrak.tolist()
    s = np.empty(len(dus), dtype=np.int8)
    d = 0
    for t in range(len(dus)):
        if d == 0:
            if dus[t] and (not bay[t] or rf_iyi[t]):
                d = 1
        else:
            if fso_ust[t] or (bay[t] and fso_alt[t]):
                d = 0
        s[t] = d
    return s


def mrc_kurtarma(s, gF_kb, gR_kb, bayrak, kesinti_dB):
    esik = db2lin(kesinti_dB)
    secilen = np.where(s == 0, gF_kb, gR_kb)
    s2 = s.copy()
    s2[(secilen < esik) & (gF_kb + gR_kb >= esik) & (~bayrak)] = 2
    return s2


def tum_kurallar(gF_kb, gR_kb, bayrak, tek_dB, alt_dB, ust_dB, kesinti_dB):
    n = len(gF_kb)
    s5 = cift_esik_kf(gF_kb, gR_kb, bayrak, alt_dB, ust_dB)
    return {
        "sadece_fso": sadece_fso(n),
        "sadece_rf": sadece_rf(n),
        "tek_esik": tek_esik(gF_kb, tek_dB),
        "cift_esik": cift_esik(gF_kb, alt_dB, ust_dB),
        "cift_esik_kf": s5,
        "cift_esik_kf_mrc": mrc_kurtarma(s5, gF_kb, gR_kb, bayrak, kesinti_dB),
    }
