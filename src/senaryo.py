import json

import numpy as np
import pandas as pd

from .ayarlar import SONUC_KLASORU
from .kanal import Kanal
from .saldiri import karistirma_uygula
from .kurallar import tum_kurallar, KURAL_ADLARI

ESIK_DOSYASI = SONUC_KLASORU / "secilen_esikler.json"


def esikleri_oku(ayar):
    if ESIK_DOSYASI.exists():
        return json.loads(ESIK_DOSYASI.read_text(encoding="utf-8"))
    return {"tek_dB": 7.0, "alt_dB": 5.0, "ust_dB": 8.0, "kaynak": "Shah2021 baslangic"}


def senaryo_calistir(ayar, hava="acik", tohum=2, karistirma=False, JNR_dB=None,
                     esikler=None, kurallar=None, Rs_listesi=None, etiket=None, **kanal_arg):
    from .olcutler import olc
    es = esikler or esikleri_oku(ayar)
    k = Kanal(ayar, hava=hava, tohum=tohum, **kanal_arg)
    jam = karistirma_uygula(k, ayar, JNR_dB=JNR_dB, tohum=10_000 + tohum, aktif=karistirma)
    durumlar = tum_kurallar(k.gF_kb, jam["gR_kb_jam"], jam["bayrak"],
                            es["tek_dB"], es["alt_dB"], es["ust_dB"], ayar["esikler"]["kesinti_dB"])
    satirlar = []
    for ad, s in durumlar.items():
        if kurallar and ad not in kurallar:
            continue
        m = olc(s, k, jam, ayar, Rs_listesi)
        satirlar.append(dict(senaryo=etiket or hava, hava=hava, tohum=tohum,
                             karistirma=karistirma,
                             JNR_dB=(JNR_dB if JNR_dB is not None else ayar["karistirma"]["JNR_dB"])
                             if karistirma else None,
                             kural=ad, kural_adi=KURAL_ADLARI[ad],
                             FSO_ort_snr_dB=k.fso_detay["ortalama_snr_dB"], **m))
    return pd.DataFrame(satirlar)


def cok_tohumlu(ayar, ek_sutunlar=None, tohumlar=None, **kw):
    tohumlar = tohumlar or ayar["tekrar"]["dogrulama_tohumlari"]
    df = pd.concat([senaryo_calistir(ayar, tohum=t, **kw) for t in tohumlar], ignore_index=True)
    for ad, deger in (ek_sutunlar or {}).items():
        df[ad] = deger
    return df


def ozetle(df, grup, olcutler=("OP", "SOP", "SR", "gecis_per_s", "veri_hizi_Mbps",
                               "RF_karistirmada", "SinifA_guvenli_Rs1.587")):
    from scipy.stats import t as t_dag
    olcutler = [o for o in olcutler if o in df.columns]
    g = df.groupby(list(grup), dropna=False, sort=False)[olcutler]
    ort, ss, n = g.mean(), g.std(ddof=1), g.count()
    yari = ss * t_dag.ppf(0.975, n - 1) / np.sqrt(n)
    sonuc = ort.copy()
    for o in olcutler:
        sonuc[o + "_gA95"] = yari[o]
    return sonuc.reset_index()
