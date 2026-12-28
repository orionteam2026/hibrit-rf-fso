import numpy as np
from scipy.integrate import quad
from scipy.special import erf

from .ayarlar import db2lin, lin2db, dbm2watt

BOLTZMANN_dBm_Hz = -174.0


def egik_mesafe(ayar):
    g = ayar["geometri"]
    return g["haps_yukseklik_m"] / np.cos(np.deg2rad(g["tepe_acisi_derece"]))


def cn2(h, ruzgar, cn2_0):
    return (0.00594 * (ruzgar / 27.0) ** 2 * (1e-5 * h) ** 10 * np.exp(-h / 1000.0)
            + 2.7e-16 * np.exp(-h / 1500.0)
            + cn2_0 * np.exp(-h / 100.0))


def _integral(f, a, b):
    noktalar = [p for p in (a + 100, a + 1000, a + 5000) if a < p < b]
    sonuc, _ = quad(f, a, b, limit=500, points=noktalar or None)
    return sonuc


def turbulans_parametreleri(ayar, ruzgar=None):
    g, f = ayar["geometri"], ayar["fso"]
    hk, hl = float(g["haps_yukseklik_m"]), float(g["yer_yukseklik_m"])
    theta = np.deg2rad(g["tepe_acisi_derece"])
    sec = 1.0 / np.cos(theta)
    lam = f["dalga_boyu_m"]
    k1 = 2 * np.pi / lam
    w = f["ruzgar_m_s"] if ruzgar is None else ruzgar
    c0 = f["cn2_0"]
    L = hk - hl

    ic = lambda h: cn2(h, w, c0) * (1 - (h - hl) / L) ** (5 / 6) * ((h - hl) / L) ** (5 / 6)
    rytov = 2.25 * k1 ** (7 / 6) * L ** (5 / 6) * sec ** (11 / 6) * _integral(ic, hl, hk)

    cn2_int = _integral(lambda h: cn2(h, w, c0), hl, hk)
    r = (0.42 * sec * k1 ** 2 * cn2_int) ** (-3 / 5)

    W0, F0 = f["W0_m"], f["F0_m"]
    dk = egik_mesafe(ayar)
    Theta = 1.0 - (0.0 if np.isinf(F0) else dk / F0)
    Lam = 2 * dk / (k1 * W0 ** 2)
    W = W0 * np.sqrt(Theta ** 2 + Lam ** 2)

    Cr = 2 * np.pi
    q = Cr ** 2 * W0 ** 2 / r ** 2
    sigma_pe2 = (0.54 * L ** 2 * sec ** 2 * (lam / (2 * W0)) ** 2 * (2 * W0 / r) ** (5 / 3)
                 * (1 - (q / (1 + q)) ** (1 / 6)))
    delta_pe = sigma_pe2 / dk

    s = np.sqrt(rytov)
    sapma_terimi = 5.95 * L ** 2 * sec ** 2 * (2 * W0 / r) ** (5 / 3) * (delta_pe / W) ** 2
    alfa = 1.0 / (sapma_terimi + np.exp(0.49 * rytov / (1 + 0.56 * s ** (12 / 5)) ** (7 / 6)) - 1)
    beta = 1.0 / (np.exp(0.51 * rytov / (1 + 0.69 * s ** (12 / 5)) ** (5 / 6)) - 1)

    return dict(rytov=rytov, fried_r_m=r, W_m=W, sigma_pe2=sigma_pe2,
                sapma_terimi=sapma_terimi, alfa=alfa, beta=beta,
                parilti_indeksi=1 / alfa + 1 / beta + 1 / (alfa * beta))


def kappa(zeta):
    return zeta ** 2 / (zeta ** 2 + 1)


def aciklik_A0(aciklik_yaricapi, W):
    v = np.sqrt(np.pi) * aciklik_yaricapi / (np.sqrt(2) * W)
    return erf(v) ** 2


def hava_kaybi_dB(ayar, hava, katman_km=None):
    z = ayar["hava"]["zayiflama_dB_km"][hava]
    katman = ayar["hava"]["katman_kalinligi_km"] if katman_km is None else katman_km
    yol_km = katman / np.cos(np.deg2rad(ayar["geometri"]["tepe_acisi_derece"]))
    return z * yol_km


def fso_ortalama_snr(ayar, hava="acik", katman_km=None, turb=None):
    f = ayar["fso"]
    turb = turb or turbulans_parametreleri(ayar)
    dk = egik_mesafe(ayar)
    b = f["algilama_b"]
    Ff = 4 * np.pi * dk / f["dalga_boyu_m"]
    k = kappa(f["zeta"])
    A0 = aciklik_A0(f["aciklik_yaricapi_m"], turb["W_m"])
    kayip = hava_kaybi_dB(ayar, hava, katman_km)
    Ip = db2lin(-kayip)
    pay = (f["eta"] * dbm2watt(f["verici_gucu_dBm"]) * db2lin(f["verici_kazanc_dB"])
           * db2lin(f["alici_kazanc_dB"]) * k * Ip * A0)
    gamma = pay / (Ff ** b * f["gurultu_varyansi"])
    return float(gamma), dict(Ff_dB=20 * np.log10(Ff), A0=A0, A0_dB=lin2db(A0),
                              kappa=k, hava_kaybi_dB=kayip, ortalama_snr_dB=float(lin2db(gamma)))


def rf_ortalama_snr(ayar):
    r = ayar["rf"]
    d = egik_mesafe(ayar)
    yol = 20 * np.log10(r["dalga_boyu_m"] / (4 * np.pi)) - 10 * r["yol_kaybi_ussu"] * np.log10(d)
    alinan = r["verici_gucu_dBm"] + r["verici_kazanc_dB"] + r["alici_kazanc_dB"] + yol
    snr_db = alinan - r["gurultu_dBm"]
    return float(db2lin(snr_db)), dict(yol_kaybi_dB=-yol, alinan_dBm=alinan, ortalama_snr_dB=snr_db)


def rf_bant_genisligi(ayar):
    return 10 ** ((ayar["rf"]["gurultu_dBm"] - BOLTZMANN_dBm_Hz) / 10)


def butce_ozeti(ayar, hava="acik", katman_km=None):
    turb = turbulans_parametreleri(ayar)
    gF, fd = fso_ortalama_snr(ayar, hava, katman_km, turb)
    gR, rd = rf_ortalama_snr(ayar)
    return dict(egik_mesafe_km=egik_mesafe(ayar) / 1e3, **turb,
                fso=fd, rf=rd, rf_bant_MHz=rf_bant_genisligi(ayar) / 1e6,
                gF=gF, gR=gR)
