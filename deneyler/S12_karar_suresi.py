import sys
import time
import tracemalloc
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import numpy as np
import pandas as pd

from src import olcutler
from src.ayarlar import ayar_oku, db2lin, SONUC_KLASORU
from src.kanal import Kanal
from src.kurallar import tum_kurallar
from src.saldiri import karistirma_uygula
from src.senaryo import esikleri_oku

CIKTI = SONUC_KLASORU / "S12"
TEKRAR = 20
ADIM_US = 100.0          # Karar aralığı 0,1 ms


class KararBirimi:
    """Katman 2 ve Katman 3'ün her 0,1 ms'de verdiği karar. Tek ölçüm alır, tek karar döndürür."""
    __slots__ = ("alt", "ust", "kesinti", "gF", "gR", "gM", "rf")

    def __init__(self, alt, ust, kesinti, gF, gR, gM):
        self.alt, self.ust, self.kesinti = alt, ust, kesinti
        self.gF, self.gR, self.gM = gF, gR, gM
        self.rf = False

    def karar(self, snr_fso, snr_rf, alarm, saldiri):
        if self.rf:
            if snr_fso >= self.ust or (alarm and snr_fso >= self.alt):
                self.rf = False
        elif snr_fso < self.alt and (not alarm or snr_rf >= self.ust):
            self.rf = True
        if self.rf:
            hat, snr, esik = 1, snr_rf, self.gR
        else:
            hat, snr, esik = 0, snr_fso, self.gF
        if snr < self.kesinti and not alarm and snr_fso + snr_rf >= self.kesinti:
            hat, snr, esik = 2, snr_fso + snr_rf, self.gM
        kabul = snr >= self.kesinti and snr >= esik and not (saldiri and hat)
        return hat, kabul


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    ayar = ayar_oku()
    es = esikleri_oku(ayar)
    kes = db2lin(ayar["esikler"]["kesinti_dB"])
    d = ayar["dinleme"]
    satir = []
    for hava in ("acik", "pus"):
        for saldiri in (False, True):
            k = Kanal(ayar, hava=hava, tohum=2)
            jam = karistirma_uygula(k, ayar, tohum=10_002, aktif=saldiri)
            s = tum_kurallar(k.gF_kb, jam["gR_kb_jam"], jam["bayrak"], es["tek_dB"], es["alt_dB"], es["ust_dB"],
                             ayar["esikler"]["kesinti_dB"])["cift_esik_kf_mrc"]
            q = olcutler._dinleyici_nicelikleri(k, d["gizlilik_payi_eps"], d["isbirlikli"])
            gg = [float(olcutler.gizlilik_esigi(x, d["Rs_bit_s_Hz"])) for x in q]
            sn = olcutler._saniye_karari(jam["bayrak"], k.adim_s, ayar["karistirma"]["saniye_karar_esigi"])
            g = np.where(s == 0, k.gF_kb, np.where(s == 1, jam["gR_kb_jam"], k.gF_kb + jam["gR_kb_jam"]))
            kabul = (g >= kes) & (g >= np.array(gg)[s]) & ~(sn & (s > 0))
            veri = list(zip(k.gF_kb.tolist(), jam["gR_kb_jam"].tolist(), jam["bayrak"].tolist(), sn.tolist()))
            arg = (float(db2lin(es["alt_dB"])), float(db2lin(es["ust_dB"])), float(kes), *gg)

            b = KararBirimi(*arg)
            c = [b.karar(*x) for x in veri]
            ayni = [x[0] for x in c] == s.tolist() and [x[1] for x in c] == kabul.tolist()
            sureler = []
            for _ in range(TEKRAR):
                karar = KararBirimi(*arg).karar
                t0 = time.perf_counter()
                for x in veri:
                    karar(*x)
                sureler.append((time.perf_counter() - t0) / len(veri) * 1e6)
            tracemalloc.start()
            b = KararBirimi(*arg)
            for i in range(10_000):
                b.karar(*veri[i])
            bellek = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            satir.append(dict(hava=hava, saldiri=saldiri, karar_sayisi=len(veri), ayni_karar=ayni,
                              medyan_us=np.median(sureler), en_cok_us=max(sureler),
                              aralik_payi_yuzde=100 * np.median(sureler) / ADIM_US, bellek_bayt=bellek))
    o = pd.DataFrame(satir)
    o.to_csv(CIKTI / "S12_karar_suresi.csv", index=False, encoding="utf-8-sig")
    print(o.round(4).to_string(index=False))
    if not o.ayni_karar.all():
        sys.exit("HATA: adım adım verilen kararlar simülasyondakilerden farklı")


if __name__ == "__main__":
    main()
