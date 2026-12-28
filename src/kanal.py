import numpy as np
from scipy.signal import lfilter
from scipy.special import ndtr, gammaincinv

from .ayarlar import db2lin
from .butce import turbulans_parametreleri, fso_ortalama_snr, rf_ortalama_snr, kappa


def iliskili_normal(n, rho, rng):
    e = rng.standard_normal(n)
    c = np.sqrt(1.0 - rho ** 2)
    s = c * e
    s[0] = e[0]
    return lfilter([1.0], [1.0, -rho], s)


def gamma_ornek(z, sekil, ortalama=1.0):
    u = np.clip(ndtr(z), 1e-15, 1 - 1e-15)
    return gammaincinv(sekil, u) * (ortalama / sekil)


def yonlendirme_ornek(z, zeta):
    u = np.clip(ndtr(z), 1e-15, 1 - 1e-15)
    return u ** (1.0 / zeta ** 2)


class Kanal:

    def __init__(self, ayar, hava="acik", tohum=1, katman_km=None, uyum_suresi_ms=None,
                 rho_kb=None, gecikme=None, fark_dB=None, turb_override=None, n=None):
        z = ayar["zaman"]
        self.n = int(n or z["adim_sayisi"])
        self.adim_s = z["adim_ms"] * 1e-3
        tau = z["uyum_suresi_ms"] if uyum_suresi_ms is None else uyum_suresi_ms
        self.rho_zaman = float(np.exp(-z["adim_ms"] / tau))
        rng = np.random.default_rng(tohum)

        turb = turbulans_parametreleri(ayar)
        if turb_override:
            turb = {**turb, **turb_override}
        self.alfa, self.beta = turb["alfa"], turb["beta"]
        self.ortF, self.fso_detay = fso_ortalama_snr(ayar, hava, katman_km, turb)
        self.olcekR, self.rf_detay = rf_ortalama_snr(ayar)
        f, r, d = ayar["fso"], ayar["rf"], ayar["dinleme"]
        fark = d["fark_dB"] if fark_dB is None else fark_dB
        self.zeta, self.b = f["zeta"], f["algilama_b"]
        self.kap = kappa(self.zeta)

        adlar = ["Fa", "Fb", "Fp", "R1", "R2", "S1", "S2", "EFa", "EFb", "EFp", "ER", "J"]
        self.z = {a: iliskili_normal(self.n, self.rho_zaman, rng) for a in adlar}

        self.gF = self._fso(self.z["Fa"], self.z["Fb"], self.z["Fp"], self.ortF)
        self.gR = self._rf(self.z, r)
        self.eF = self._fso(self.z["EFa"], self.z["EFb"], self.z["EFp"], self.ortF * db2lin(-fark))
        self.eR = gamma_ornek(self.z["ER"], d["dinleyici_rf_m"], self.olcekR * db2lin(-fark))
        self.jam_kanal = -np.log(np.clip(1 - ndtr(self.z["J"]), 1e-15, 1))

        kb = ayar["kanal_bilgisi"]
        self.rho_kb = kb["rho"] if rho_kb is None else rho_kb
        self.gecikme = int(kb["gecikme_adim"] if gecikme is None else gecikme)
        zk = {a: self._tahmin(self.z[a], rng) for a in ["Fa", "Fb", "Fp", "R1", "R2", "S1", "S2"]}
        self.gF_kb = self._fso(zk["Fa"], zk["Fb"], zk["Fp"], self.ortF)
        self.gR_kb = self._rf(zk, r)

    def _fso(self, za, zb, zp, ortalama):
        It = gamma_ornek(za, self.alfa) * gamma_ornek(zb, self.beta)
        Xp = yonlendirme_ornek(zp, self.zeta)
        return ortalama * (It * Xp / self.kap) ** self.b

    def _rf(self, z, r):
        X1 = gamma_ornek(z["R1"], r["m1"], r["m1"])
        X2 = gamma_ornek(z["R2"], r["m2"], r["m2"])
        Y1 = gamma_ornek(z["S1"], r["a1"], r["a1"])
        Y2 = gamma_ornek(z["S2"], r["a2"], r["a2"])
        return self.olcekR * X1 * X2 / (r["m1"] * r["m2"] * Y1 * Y2)

    def _tahmin(self, zi, rng):
        zh = zi if self.rho_kb >= 1 else (self.rho_kb * zi
                                          + np.sqrt(1 - self.rho_kb ** 2) * rng.standard_normal(self.n))
        if self.gecikme > 0:
            zh = np.concatenate([np.full(self.gecikme, zh[0]), zh[:-self.gecikme]])
        return zh
