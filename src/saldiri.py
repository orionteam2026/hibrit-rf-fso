import numpy as np
from scipy.special import gammaincinv

from .ayarlar import db2lin, lin2db


def karistirma_durumu(n, p_basla, p_devam, rng):
    u = rng.random(n)
    acik = np.zeros(n, dtype=bool)
    durum = False
    for t in range(n):
        durum = (u[t] < p_devam) if durum else (u[t] < p_basla)
        acik[t] = durum
    return acik


def agc_esigi_dB(pencere, yanlis_alarm):
    return float(lin2db(gammaincinv(pencere, 1 - yanlis_alarm) / pencere))


def karistirma_uygula(kanal, ayar, JNR_dB=None, tohum=99, aktif=True):
    k = ayar["karistirma"]
    JNR = db2lin(k["JNR_dB"] if JNR_dB is None else JNR_dB)
    rng = np.random.default_rng(tohum)
    n = kanal.n
    acik = karistirma_durumu(n, k["baslama_olasiligi"], k["devam_olasiligi"], rng) if aktif \
        else np.zeros(n, dtype=bool)
    Pj = np.where(acik, JNR * kanal.jam_kanal, 0.0)
    gR_jam = kanal.gR / (1.0 + Pj)
    gR_kb_jam = kanal.gR_kb / (1.0 + Pj)

    W = int(k["pencere_ornek"])
    P_olc = (1.0 + Pj) * rng.gamma(W, 1.0 / W, n)
    esik = agc_esigi_dB(W, k["yanlis_alarm"])
    bayrak = lin2db(P_olc) > esik
    return dict(gR_jam=gR_jam, gR_kb_jam=gR_kb_jam, acik=acik, bayrak=bayrak, esik_dB=esik,
                Pj=Pj)
