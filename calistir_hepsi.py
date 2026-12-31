import os
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent
SIRA = ["T0_dogrulama", "T2_esik_taramasi", "T1_hava", "T3_karistirma", "T4_gizlilik",
        "T5_cift_zorlanma", "T6_kanal_bilgisi", "T7_dayaniklilik", "T8_bilgi_modeli",
        "S1_hat_tablosu", "S2_sistem", "S3_gorev_modlari", "S4_tablo_duyarliligi",
        "S5_guvenli_kapasite_kontrolu", "S6_planlayici_esigi", "S7_bilgi_modeli", "S8_olcum_gecikmesi",
        "S9_katman_katkisi", "S10_gecikme_payi", "S11_gizlilik_rakipleri", "S12_karar_suresi",
        "S13_kisa_bekleme", "ozet_tablosu",
        "istatistik_testleri", "ek1_parametre_tablosu"]


def main():
    secim = sys.argv[1:]
    for ad in SIRA:
        if secim and not any(ad.startswith(s) for s in secim):
            continue
        yol = KOK / "deneyler" / f"{ad}.py"
        print(f"\n=== {ad} ===", flush=True)
        t = time.time()
        ortam = dict(os.environ, PYTHONIOENCODING="utf-8")
        sonuc = subprocess.run([sys.executable, str(yol)], cwd=KOK, env=ortam)
        print(f"--- {ad}: {time.time() - t:.0f} s", flush=True)
        if sonuc.returncode != 0:
            print(f"HATA: {ad} basarisiz oldu, durduruluyor.")
            sys.exit(sonuc.returncode)
    print("\nTamamlandi. Sonuclar 'sonuclar/' klasorunde.")


if __name__ == "__main__":
    main()
