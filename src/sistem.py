from collections import deque
import math

import numpy as np
import pandas as pd

LAZER_ACIK = ("acik", "pus")
HAVALAR = ["acik", "pus", "orta_yagmur", "siddetli_yagmur", "hafif_sis", "orta_sis"]
POLITIKALAR = ["sadece_rf", "sadece_fso_sakla", "hava_duyarli", "tek_esik", "cift_esik",
               "cift_esik_oncelikli", "onerilen", "onerilen_tahminsiz", "onerilen_siniflamasiz"]
POLITIKA_ADI = {
    "sadece_rf": "Sadece RF",
    "sadece_fso_sakla": "Sadece lazer + sakla",
    "hava_duyarli": "Hava duyarlı (Yahia)",
    "tek_esik": "Tek eşik",
    "cift_esik": "Çift eşik",
    "cift_esik_oncelikli": "Çift eşik + öncelik",
    "onerilen": "Önerilen (3 katman)",
    "onerilen_tahminsiz": "Önerilen − tahmin",
    "onerilen_siniflamasiz": "Önerilen − sınıflama",
}
HAT_KURALI = {"tek_esik": "tek_esik", "cift_esik": "cift_esik", "cift_esik_oncelikli": "cift_esik",
              "onerilen": "cift_esik_kf_mrc",
              "onerilen_tahminsiz": "cift_esik_kf_mrc", "onerilen_siniflamasiz": "cift_esik_kf_mrc"}


class HatTablosu:

    def __init__(self, df):
        self.d = {}
        self.pay = {}
        self.s_veri = {}
        self.satir = {}
        self._kabul = {}
        for _, r in df.iterrows():
            anahtar = (r["saldiri"], r["hava"], r["kural"])
            op = float(r["OP"])
            guv = float(r["SinifA_guvenli_Rs1.587"])
            s = 0.0 if op >= 0.999 else min(1.0, guv / (1.0 - op))
            self.d[anahtar] = (
                float(r["veri_hizi_Mbps"]) * 1e6, op, s, float(r["RF_karistirmada"])
                if not pd.isna(r["RF_karistirmada"]) else 0.0)
            self.s_veri[anahtar] = float(r["guv_veri"]) if "guv_veri" in r else s
            self.satir[anahtar] = r
            fso = float(r.get("FSO_orani", 0.0)); mrc = float(r.get("MRC_orani", 0.0) or 0.0)
            rf = float(r["RF_orani"]) if "RF_orani" in r and not pd.isna(r["RF_orani"]) else 1.0 - fso - mrc
            self.pay[(r["saldiri"], r["hava"], r["kural"])] = (fso + mrc, rf + mrc)

    def al(self, saldiri, hava, kural):
        return self.d[(saldiri, hava, kural)]

    def kabul(self, saldiri, hava, kural, eps, algilandi, agirlik="zaman"):
        k = (saldiri, hava, kural, eps, algilandi, agirlik)
        if k in self._kabul:
            return self._kabul[k]
        r = self.satir[(saldiri, hava, kural)]
        e = f"_e{eps:g}_{'alg' if algilandi else 'algyok'}"
        ek = "_veri" if agirlik == "veri" else ""
        try:
            sonuc = (float(r["K_hiz_Mbps" + e]) * 1e6, float(r["K_risk" + ek + e]),
                     float(r["D_risk" + ek + e]))
            self._kabul[k] = sonuc
            return sonuc
        except KeyError as hata:
            raise KeyError(f"S1 tablosunda {hata} yok: once deneyler/S1_hat_tablosu.py calistirilmali "
                           f"(eps={eps:g} gizlilik_payi_tarama icinde olmali)") from None

    def guvenli_pay(self, saldiri, hava, kural, agirlik="zaman"):
        k = (saldiri, hava, kural)
        return self.s_veri[k] if agirlik == "veri" else self.d[k][2]

    def verici_payi(self, saldiri, hava, kural):
        return self.pay[(saldiri, hava, kural)]


def _ustel_donemler(n, ort_adim, rng):
    sureler = []
    toplam = 0
    while toplam < n:
        s = max(1, int(math.ceil(rng.exponential(ort_adim))))
        sureler.append(s)
        toplam += s
    return sureler


def surecleri_uret(p, tohum):
    r_hava, r_tahmin, r_saldiri, r_gecis = [np.random.default_rng(s)
                                            for s in np.random.SeedSequence(tohum).spawn(4)]
    n = p["n"]
    rng = r_hava
    m = np.array(p["hava_sure_adim"], dtype=float)
    pi = np.array(p["hava_olasilik"], dtype=float)
    q = pi / m
    q /= q.sum()
    hava = np.empty(n, dtype=np.int8)
    t = 0
    while t < n:
        d = rng.choice(6, p=q)
        s = max(1, int(math.ceil(rng.exponential(m[d]))))
        hava[t:t + s] = d
        t += s
    lazer_ok = np.isin(hava, [HAVALAR.index(h) for h in LAZER_ACIK])

    kosu_bitis_tahmini = np.empty(n, dtype=np.int64)
    sinir = np.flatnonzero(np.diff(lazer_ok.astype(np.int8))) + 1
    baslar = np.concatenate([[0], sinir])
    bitisler = np.concatenate([sinir, [n]])
    for b, e in zip(baslar, bitisler):
        gercek = e - b
        u, iklim = r_tahmin.random(), max(1, int(r_tahmin.exponential(m[hava[b]])))
        tahmin = gercek if u < p["tahmin_dogrulugu"] else iklim
        kosu_bitis_tahmini[b:e] = b + tahmin

    saldiri = np.zeros(n, dtype=bool)
    t = 0
    acik = False
    while t < n:
        ort = p["saldiri_acik_adim"] if acik else p["saldiri_kapali_adim"]
        s = max(1, int(math.ceil(r_saldiri.exponential(ort))))
        saldiri[t:t + s] = acik
        t += s
        acik = not acik

    gecis = np.zeros(n, dtype=bool)
    gun = int(round(86400 / p["adim_s"]))
    Tg = p["gecis_adim"]
    for g0 in range(0, n, gun):
        for _ in range(100):
            bas = np.sort(r_gecis.integers(0, max(1, gun - Tg), p["gecis_sayisi"]))
            if p["gecis_sayisi"] == 1 or np.all(np.diff(bas) > Tg):
                break
        for b in bas:
            gecis[g0 + b:min(n, g0 + b + Tg)] = True
    return dict(hava=hava, lazer_ok=lazer_ok, tahmin_bitis=kosu_bitis_tahmini,
                saldiri=saldiri, gecis=gecis)


def politika_calistir(pol, sur, tablo, p):
    n, dt = p["n"], p["adim_s"]
    hava, lazer_ok, tahmin_bitis = sur["hava"], sur["lazer_ok"], sur["tahmin_bitis"]
    saldiri, gecis = sur["saldiri"], sur["gecis"]
    jam_ad = p["saldiri_adi"]
    siniflama = pol in ("onerilen", "onerilen_tahminsiz")
    tahminli = pol in ("onerilen", "onerilen_siniflamasiz")
    oncelikli = pol == "cift_esik_oncelikli"
    T_hiz, T_mod, T_min = p["hizalama_adim"], p["mod_gecis_adim"], p["asgari_pencere_adim"]
    bilgi = p["bilgi_modeli"]
    if bilgi not in ("gercekci", "ideal", "bilgisiz"):
        raise ValueError(f"bilinmeyen bilgi modeli: {bilgi}")
    eps = p["gizlilik_eps"]
    agirlik = p["risk_agirligi"]
    g_alg = p["algilama_gecikmesi_adim"]
    saldiri_bilinen = saldiri.copy()
    for k in range(1, g_alg + 1):
        saldiri_bilinen[k:] &= saldiri[:-k]
        saldiri_bilinen[:k] = False
    W_max = p["azami_bekleme_adim"]
    onerilen_kurali = p.get("onerilen_kurali", "cift_esik_kf_mrc")
    P_F, P_R = p["P_fso_W"], p["P_rf_W"]

    uretim_B = p["buyuk_bit_s"] * dt
    uretim_A = p["kritik_bit_s"] * dt
    aktarim = p["uydu_haps_bit_s"] * dt

    uydu_A = uydu_B = 0.0
    uydu_A_uretim0 = 0
    haps_B = 0.0
    kuyrukA = deque()
    kuyrukB = deque()
    haps_A_toplam = 0.0

    hizali = False
    hizalaniyor = 0
    izin_kosu = True
    onceki_lazer_ok = False
    onceki_mod = None
    kesinti_kalan = 0
    gecis_sayaci_once = False
    gecis_ici_adim = 0

    st = dict(teslim_A=0.0, acikta_A=0.0, gecikme_agirlikli=0.0, gecikme_maks=0, qA=0.0,
              u_gen=-1.0, zorunlu_A=0.0, acikta_zorunlu=0.0)
    teslim_B = 0.0
    birikim_B_toplam = 0.0
    rf_jam_kullanim = 0.0
    jam_adim = hizali_adim = mod_gecis = edinim = 0
    kesinti_ort = hiz_toplam = 0.0
    enerji_J = 0.0
    gonderilen_bit = 0.0
    u_ideal = -1.0
    aoi_toplam = aoi_fark = 0.0
    aoi_adim = 0
    alim_yasi = []

    def kritik_gonder(t, x_max, aciklik):
        kalan = x_max
        gonderilen = 0.0
        while kuyrukA and kalan > 0:
            q = kuyrukA[0]
            x = min(q[1], kalan)
            q[1] -= x
            st["qA"] -= x
            kalan -= x
            gonderilen += x
            bekledi = t - q[0]
            st["teslim_A"] += x
            st["acikta_A"] += x * aciklik
            st["gecikme_agirlikli"] += x * bekledi
            st["gecikme_maks"] = max(st["gecikme_maks"], bekledi)
            if q[1] <= 1e-9:
                st["u_gen"] = max(st["u_gen"], q[3])
                alim_yasi.append(t - q[0])
                kuyrukA.popleft()
        return gonderilen

    for t in range(n):
        uydu_A += uretim_A
        uydu_B += uretim_B
        if gecis[t]:
            gecis_ici_adim = gecis_ici_adim + 1 if gecis_sayaci_once else 1
            gecis_sayaci_once = True
            if gecis_ici_adim > T_hiz:
                k = aktarim
                a = min(uydu_A, k)
                uydu_A -= a
                k -= a
                b = min(uydu_B, k)
                uydu_B -= b
                if a > 0:
                    kuyrukA.append([t, a, uydu_A_uretim0, t, a])
                    uydu_A_uretim0 = t + 1
                    u_ideal = t
                    st["qA"] += a
                    haps_A_toplam += a
                haps_B += b
                if b > 0:
                    kuyrukB.append([t, b])
        else:
            gecis_sayaci_once = False

        lok = lazer_ok[t]
        if pol != "sadece_rf":
            if not lok:
                hizali = False
                hizalaniyor = 0
            else:
                if not onceki_lazer_ok:
                    if tahminli:
                        kalan = tahmin_bitis[t] - t
                        izin_kosu = kalan >= T_hiz + T_min
                    else:
                        izin_kosu = True
                if not hizali:
                    if hizalaniyor > 0:
                        hizalaniyor -= 1
                        if hizalaniyor == 0:
                            hizali = True
                    elif izin_kosu:
                        edinim += 1
                        if T_hiz <= 0:
                            hizali = True
                        else:
                            hizalaniyor = T_hiz
        onceki_lazer_ok = lok
        if hizali:
            hizali_adim += 1

        h = HAVALAR[hava[t]]
        js = jam_ad if saldiri[t] else "yok"
        if pol == "sadece_rf":
            mod = "sadece_rf"
        elif pol == "sadece_fso_sakla":
            mod = "sadece_fso" if hizali else "yok"
        elif pol == "hava_duyarli":
            mod = "sadece_fso" if (hizali and p["hava_haritasi"][h] == "fso") else "sadece_rf"
        elif pol in ("onerilen", "onerilen_tahminsiz", "onerilen_siniflamasiz"):
            mod = onerilen_kurali if hizali else "sadece_rf"
        else:
            mod = HAT_KURALI[pol] if hizali else "sadece_rf"

        if onceki_mod is not None and mod != onceki_mod:
            mod_gecis += 1
            kesinti_kalan = T_mod
        onceki_mod = mod

        K_hiz, K_risk, D_risk = 0.0, 0.0, 1.0
        if mod == "yok":
            hiz, op, s, rfj = 0.0, 1.0, 0.0, 0.0
            payF, payR = 0.0, 0.0
        else:
            hiz, op, s, rfj = tablo.al(js, h, mod)
            payF, payR = tablo.verici_payi(js, h, mod)
            if agirlik == "veri":
                s = tablo.guvenli_pay(js, h, mod, "veri")
            if siniflama and bilgi == "gercekci":
                K_hiz, K_risk, D_risk = tablo.kabul(js, h, mod, eps,
                                                    algilandi=bool(saldiri_bilinen[t]), agirlik=agirlik)
        if kesinti_kalan > 0:
            kesinti_kalan -= 1
            hiz, op, K_hiz = 0.0, 1.0, 0.0
        kesinti_ort += op
        hiz_toplam += hiz
        if saldiri[t]:
            jam_adim += 1
            if mod == "sadece_rf":
                rf_jam_kullanim += 1.0
            elif mod != "yok" and mod != "sadece_fso":
                rf_jam_kullanim += rfj

        C = hiz * dt
        gA = gB = 0.0
        if siniflama:
            if bilgi == "gercekci":
                C_guv, risk_guv, risk_zorunlu = K_hiz * dt, K_risk, D_risk
            elif bilgi == "ideal":
                C_guv, risk_guv, risk_zorunlu = C * s, 0.0, 1.0
            else:
                C_guv, risk_guv, risk_zorunlu = C * s, 1.0 - s, 1.0
            gA += kritik_gonder(t, C_guv, risk_guv)
            kalan_C = C - gA
            if kuyrukA and kalan_C > 0 and W_max < 10**12:
                if C_guv <= 0.0 and tahminli:
                    if lok:
                        beklenen = hizalaniyor + (0 if hizali else T_hiz)
                    else:
                        beklenen = max(0, tahmin_bitis[t] - t) + T_hiz
                else:
                    beklenen = None
                while kuyrukA and kalan_C > 0:
                    bekledi = t - kuyrukA[0][0]
                    acil = bekledi >= W_max or (beklenen is not None and beklenen > W_max - bekledi)
                    if not acil:
                        break
                    x = kritik_gonder(t, min(kuyrukA[0][1], kalan_C), risk_zorunlu)
                    st["zorunlu_A"] += x
                    st["acikta_zorunlu"] += x * risk_zorunlu
                    kalan_C -= x
                    gA += x
            gB = min(haps_B, kalan_C)
        elif oncelikli:
            gA = kritik_gonder(t, C, 1.0 - s)
            gB = min(haps_B, C - gA)
        else:
            kalan_C = C
            while kalan_C > 0:
                tA = kuyrukA[0][0] if kuyrukA else None
                tB = kuyrukB[0][0] if (kuyrukB and haps_B - gB > 0) else None
                if tA is None and tB is None:
                    break
                if tB is None or (tA is not None and tA <= tB):
                    x = kritik_gonder(t, min(kuyrukA[0][1], kalan_C), 1.0 - s)
                    gA += x
                else:
                    x = min(kuyrukB[0][1], kalan_C, haps_B - gB)
                    kuyrukB[0][1] -= x
                    if kuyrukB[0][1] <= 1e-9:
                        kuyrukB.popleft()
                    gB += x
                if x <= 0:
                    break
                kalan_C -= x
        if siniflama or oncelikli:
            y = gB
            while y > 0 and kuyrukB:
                x = min(kuyrukB[0][1], y)
                kuyrukB[0][1] -= x
                y -= x
                if kuyrukB[0][1] <= 1e-9:
                    kuyrukB.popleft()
        haps_B -= gB
        teslim_B += gB
        birikim_B_toplam += uydu_B + haps_B

        gonder_t = gA + gB
        if gonder_t > 0 and C > 0:
            enerji_J += (gonder_t / C) * dt * (P_F * payF + P_R * payR)
            gonderilen_bit += gonder_t

        if st["u_gen"] >= 0:
            aoi_toplam += t - st["u_gen"]
            aoi_fark += u_ideal - st["u_gen"]
            aoi_adim += 1

    gun = n * dt / 86400
    TB = 8e12
    girdi_B = p["buyuk_bit_s"] * n * dt
    teslim_A = st["teslim_A"]
    alim = np.asarray(alim_yasi, dtype=float)
    return dict(
        politika=pol, politika_adi=POLITIKA_ADI[pol],
        B_teslim_TB_gun=teslim_B / TB / gun,
        B_teslim_orani=teslim_B / girdi_B if girdi_B > 0 else np.nan,
        B_son_birikim_TB=(uydu_B + haps_B) / TB,
        B_ort_birikim_TB=birikim_B_toplam / n / TB,
        B_ort_gecikme_saat=(birikim_B_toplam / n) / p["buyuk_bit_s"] / 3600 if p["buyuk_bit_s"] > 0 else np.nan,
        A_ort_gecikme_dk=(st["gecikme_agirlikli"] / teslim_A) * dt / 60 if teslim_A > 0 else np.nan,
        A_maks_gecikme_dk=st["gecikme_maks"] * dt / 60,
        A_acikta_orani=st["acikta_A"] / teslim_A if teslim_A > 0 else np.nan,
        A_teslim_orani=teslim_A / haps_A_toplam if haps_A_toplam > 0 else np.nan,
        A_zorunlu_orani=st["zorunlu_A"] / teslim_A if (siniflama and teslim_A > 0) else np.nan,
        A_acikta_zorunlu_payi=st["acikta_zorunlu"] / teslim_A if (siniflama and teslim_A > 0) else np.nan,
        RF_saldiri_aninda=rf_jam_kullanim / jam_adim if jam_adim else np.nan,
        lazer_hizali_orani=hizali_adim / n,
        mod_gecis_gun=mod_gecis / gun,
        edinim_gun=edinim / gun,
        ort_kesinti=kesinti_ort / n,
        ort_hiz_Gbps=hiz_toplam / n / 1e9,
        AoI_ort_saat=(aoi_toplam / aoi_adim) * dt / 3600 if aoi_adim else np.nan,
        AoI_fark_ort_s=(aoi_fark / aoi_adim) * dt if aoi_adim else np.nan,
        Alim_yasi_ort_s=float(alim.mean()) * dt if alim.size else np.nan,
        Alim_yasi_p95_s=float(np.percentile(alim, 95)) * dt if alim.size else np.nan,
        Alim_yasi_maks_s=float(alim.max()) * dt if alim.size else np.nan,
        Eb_pJ=enerji_J / gonderilen_bit * 1e12 if gonderilen_bit > 0 else np.nan,
    )


def parametreler(ayar, **degisiklik):
    s = ayar["sistem"]
    dt = s["adim_s"]
    p = dict(
        adim_s=dt,
        sure_gun=s["sure_gun"],
        gecis_sayisi=s["gecis"]["gunluk_sayi"],
        gecis_dk=s["gecis"]["sure_dk"],
        uydu_haps_Gbps=s["gecis"]["uydu_haps_hizi_Gbps"],
        hizalama_s=s["hizalama"]["sure_s"],
        mod_gecis_s=s["hizalama"]["mod_gecis_kesintisi_s"],
        buyuk_TB_gun=s["yuk"]["buyuk_TB_gun"],
        kritik_kbps=s["yuk"]["kritik_kbps"],
        azami_bekleme_s=s["yuk"]["kritik_azami_bekleme_s"],
        sure_carpani=s["hava"]["sure_carpani"],
        tahmin_dogrulugu=s["tahmin"]["dogruluk"],
        asgari_pencere_s=s["tahmin"]["asgari_pencere_s"],
        saldiri_kapali_saat=s["saldiri"]["ortalama_kapali_saat"],
        saldiri_acik_dk=s["saldiri"]["ortalama_acik_dk"],
        JNR_dB=s["saldiri"]["JNR_dB"],
        bilgi_modeli=s["bilgi"]["model"],
        algilama_gecikmesi_s=s["bilgi"]["algilama_gecikmesi_s"],
        risk_agirligi=s["bilgi"]["risk_agirligi"],
        gizlilik_eps=ayar["dinleme"]["gizlilik_payi_eps"],
    )
    p["P_fso_W"] = 10 ** (ayar["fso"]["verici_gucu_dBm"] / 10) / 1000
    p["P_rf_W"] = 10 ** (ayar["rf"]["verici_gucu_dBm"] / 10) / 1000
    p.update(degisiklik)
    p["n"] = int(p["sure_gun"] * 86400 / dt)
    p["gecis_adim"] = int(round(p["gecis_dk"] * 60 / dt))
    p["hizalama_adim"] = int(round(p["hizalama_s"] / dt))
    p["mod_gecis_adim"] = int(round(p["mod_gecis_s"] / dt))
    p["asgari_pencere_adim"] = int(round(p["asgari_pencere_s"] / dt))
    p["algilama_gecikmesi_adim"] = int(round(p["algilama_gecikmesi_s"] / dt))
    p["azami_bekleme_adim"] = (10**13 if not np.isfinite(p["azami_bekleme_s"])
                               else int(round(p["azami_bekleme_s"] / dt)))
    p["hava_olasilik"] = [s["hava"]["olasilik"][h] for h in HAVALAR]
    p["hava_sure_adim"] = [s["hava"]["ortalama_sure_dk"][h] * 60 / dt * p["sure_carpani"] for h in HAVALAR]
    p["saldiri_kapali_adim"] = p["saldiri_kapali_saat"] * 3600 / dt
    p["saldiri_acik_adim"] = p["saldiri_acik_dk"] * 60 / dt
    p["buyuk_bit_s"] = p["buyuk_TB_gun"] * 8e12 / 86400
    p["kritik_bit_s"] = p["kritik_kbps"] * 1e3
    p["uydu_haps_bit_s"] = p["uydu_haps_Gbps"] * 1e9
    p["saldiri_adi"] = f"JNR{int(p['JNR_dB'])}"
    return p


def hava_haritasi(tablo):
    harita = {}
    for h in HAVALAR:
        fso = tablo.al("yok", h, "sadece_fso")[0]
        rf = tablo.al("yok", h, "sadece_rf")[0]
        harita[h] = "fso" if (h in LAZER_ACIK and fso > rf) else "rf"
    return harita


def senaryo(ayar, tablo, tohum, politikalar=POLITIKALAR, **degisiklik):
    p = parametreler(ayar, **degisiklik)
    p["hava_haritasi"] = hava_haritasi(tablo)
    sur = surecleri_uret(p, tohum)
    satir = []
    for pol in politikalar:
        m = politika_calistir(pol, sur, tablo, p)
        m.update(tohum=tohum, **{k: v for k, v in degisiklik.items()})
        satir.append(m)
    return satir
