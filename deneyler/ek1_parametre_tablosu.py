import json
import math
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import pandas as pd

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.butce import rf_bant_genisligi
from deneyler.S1_hat_tablosu import GENIS_ESIK
from deneyler.S3_gorev_modlari import BEKLEME, MODLAR
from deneyler.S4_tablo_duyarliligi import YENI_TOHUMLAR
from deneyler.S6_planlayici_esigi import DEGERLER
from deneyler.S10_gecikme_payi import (GECIKME_ADIM, HAT_SEEDLERI, PAYLAR_DB, SECIM_HAT_SEEDLERI,
                                       SECIM_SISTEM_SEEDLERI)

A = ayar_oku()
ESIK = json.loads((SONUC_KLASORU / "secilen_esikler.json").read_text(encoding="utf-8"))
KULLANILAN = set()

KULLANILMAYAN = {"sistem.haps.konum_tutma_km"}


def g(yol):
    d = A
    for p in yol.split("."):
        d = d[p]
    if not isinstance(d, dict):
        KULLANILAN.add(yol)
    else:
        for k in d:
            g(f"{yol}.{k}")
    return d


def s(x, bas=None):
    if isinstance(x, bool):
        return "evet" if x else "hayır"
    if isinstance(x, float) and math.isinf(x):
        return "sonsuz"
    if bas is not None:
        x = round(x, bas)
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if isinstance(x, int):
        return f"{x:,}".replace(",", ".").replace("-", "−")
    t = repr(x)
    if "e" in t:
        m, e = f"{x:.4g}".split("e")
        return f"{m.replace('.', ',')} × 10^{int(e)}"
    return t.replace(".", ",").replace("-", "−")


def lst(xs, birim=""):
    return "; ".join(s(v) for v in xs) + (f" {birim}" if birim else "")


def diger(xs, temel, birim="", bas=None):
    """Temel değer dışında test edilen değerler."""
    return "; ".join(s(v, bas) for v in xs if abs(v - temel) > 1e-12) + (f" {birim}" if birim else "")


def ust(t):
    ust_k = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    while "10^" in t:
        i = t.index("10^") + 3
        j = i
        while j < len(t) and (t[j].isdigit() or t[j] == "-"):
            j += 1
        t = t[:i - 1] + t[i:j].translate(ust_k) + t[j:]
    return t


adim_ms = g("zaman.adim_ms")
satirlar = []


def grup(ad):
    satirlar.append((f"**{ad}**", "", "", ""))


def ekle(ad, deger, kaynak, tur):
    satirlar.append((ad, ust(deger), kaynak, tur))


BITHAS = "Bithas vd. (2024), Tablo 1"
KAYNAK, SECILDI, TURETILMIS = "Kaynak", "Kaynak aralığından seçildi", "Türetilmiş"
SENARYO, TASARIM, KABUL = "Senaryo parametresi", "Tasarım parametresi", "Model kabulü"
BULUNAMADI = "Kaynaklarda sayısal değer bulunamamıştır"

grup("A. Geometri")
ekle("HAPS yüksekliği", f"{s(g('geometri.haps_yukseklik_m') / 1000)} km", BITHAS, KAYNAK)
ekle("Yer istasyonu yüksekliği", f"{s(g('geometri.yer_yukseklik_m'))} m", BITHAS, KAYNAK)
ekle("Zenit (tepe) açısı", f"{s(g('geometri.tepe_acisi_derece'))}°", f"{BITHAS}; Ben Yahia vd. (2022)", KAYNAK)

grup("B. Optik (FSO) hat")
ekle("Dalga boyu", f"{s(g('fso.dalga_boyu_m') * 1e9, 0)} nm", BITHAS, KAYNAK)
ekle("Verici çıkış gücü", f"{s(g('fso.verici_gucu_dBm'))} dBm", BITHAS, KAYNAK)
ekle("Verici / alıcı kazancı", f"{s(g('fso.verici_kazanc_dB'))} dB / {s(g('fso.alici_kazanc_dB'))} dB", BITHAS, KAYNAK)
ekle("Dönüşüm verimi (η)", s(g("fso.eta")), BITHAS, KAYNAK)
ekle("Alıcı gürültü varyansı", s(g("fso.gurultu_varyansi")), f"{BITHAS}. Birimi kaynakta verilmemiştir", KAYNAK)
ekle("Yönlendirme hatası katsayısı (ζ)", s(g("fso.zeta")), BITHAS, KAYNAK)
ekle("Verici hüzme yarıçapı (W₀) ve odak uzaklığı (F₀)",
     f"{s(g('fso.W0_m') * 100)} cm; {s(g('fso.F0_m'))}", BITHAS, KAYNAK)
ekle("Rüzgâr hızı", f"{s(g('fso.ruzgar_m_s'))} m/s",
     f"{BITHAS}. Kaynakta \"4 Lm/s\" yazmaktadır, yazım hatası olarak değerlendirilmiştir", KAYNAK)
ekle("Yer seviyesinde kırılma indisi yapı sabiti (Cn²(0))", f"{s(g('fso.cn2_0'))} m^-2/3".replace("^-2/3", "⁻²ᐟ³"),
     "Bithas vd. (2024), Denklem 11", KAYNAK)
ekle("Alıcı açıklık yarıçapı", f"{s(g('fso.aciklik_yaricapi_m') * 100)} cm",
     "Shah vd. (2021), Tablo 1. Bithas vd. (2024) bu değeri vermemektedir", KAYNAK)
ekle("Algılama türü", f"yoğunluk modülasyonu, doğrudan algılama (b = {s(g('fso.algilama_b'))})",
     "Bithas vd. (2024), Denklem 5–6", KAYNAK)
ekle("Optik bant genişliği", f"{s(g('fso.bant_genisligi_Hz') / 1e9)} GHz",
     "Li vd. (2024), Tablo 3. Farklı bir sistemden alınmıştır", KAYNAK)

grup("C. RF hat")
ekle("Frekans", f"≈{s(3e8 / g('rf.dalga_boyu_m') / 1e9, 1)} GHz (dalga boyu {s(g('rf.dalga_boyu_m'))} m)", BITHAS, KAYNAK)
ekle("Verici çıkış gücü", f"{s(g('rf.verici_gucu_dBm'))} dBm", BITHAS, KAYNAK)
ekle("Verici / alıcı kazancı", f"{s(g('rf.verici_kazanc_dB'))} dB / {s(g('rf.alici_kazanc_dB'))} dB", BITHAS, KAYNAK)
ekle("Gürültü gücü (N₀)", f"{s(g('rf.gurultu_dBm'))} dBm", BITHAS, KAYNAK)
ekle("Yol kaybı üssü", s(g("rf.yol_kaybi_ussu")), BITHAS, KAYNAK)
ekle("Sönümleme parametreleri (m₁; m₂)", f"{s(g('rf.m1'))}; {s(g('rf.m2'))}", BITHAS, KAYNAK)
ekle("Gölgeleme parametreleri (α₁; α₂)", f"{s(g('rf.a1'))}; {s(g('rf.a2'))}", BITHAS, KAYNAK)
ekle("RF bant genişliği", f"≈{s(rf_bant_genisligi(A) / 1e6, 1)} MHz",
     "Gürültü gücünden N₀ = −174 + 10·log₁₀B bağıntısıyla hesaplanmıştır. "
     "Gürültü faktörü 0 dB, sıcaklık 290 K alınmıştır", TURETILMIS)
ekle("RF hattında yağmur zayıflaması", "0 dB", "1,9 GHz'te ihmal edilebilir kabul edilmiştir", KABUL)

grup("D. Hava ve optik zayıflama")
z = g("hava.zayiflama_dB_km")
adlar = {"acik": "açık", "pus": "pus", "orta_yagmur": "orta yağmur", "siddetli_yagmur": "şiddetli yağmur",
         "hafif_sis": "hafif sis", "orta_sis": "orta sis"}
ekle("Havaya bağlı optik zayıflama", "; ".join(f"{adlar[k]} {s(v)}" for k, v in z.items()) + " dB/km",
     "Li vd. (2024), Tablo 4", KAYNAK)
v0 = g("hava.katman_kalinligi_km")
ekle("Hava katmanı kalınlığı", f"{s(v0)} km ({diger(g('hava.katman_kalinligi_tarama_km'), v0, 'km')})",
     "Shah vd. (2021). Aerosoller ilk 1–2 km'de yoğunlaşır", SECILDI)

grup("E. Kanalın zaman yapısı ve ölçüm")
ekle("Hat düzeyi zaman adımı", f"{s(adim_ms)} ms",
     "Khalighi ve Uysal (2014). Kanal değişim süresinin alt sınırıdır", KABUL)
v0 = g("zaman.uyum_suresi_ms")
ekle("Kanal değişim süresi", f"{s(v0)} ms ({diger(g('zaman.uyum_suresi_tarama_ms'), v0, 'ms')})",
     "Khalighi ve Uysal (2014). Kaynaktaki aralık 0,1–10 ms'dir", SECILDI)
n = g("zaman.adim_sayisi")
ekle("Bir hat düzeyi simülasyonunun uzunluğu", f"{s(n)} adım ({s(n * adim_ms / 1000)} s)",
     "Her koşul için üretilen kanalın uzunluğudur", TASARIM)
v0 = g("kanal_bilgisi.rho")
ekle("Ölçüm doğruluğu (ρ)", f"{s(v0)} ({diger(g('kanal_bilgisi.rho_tarama'), v0)})",
     "ρ = 0,5 değeri Lei vd. (2018) çalışmasından alınmıştır", KABUL)
v0 = g("kanal_bilgisi.gecikme_adim")
gecikmeler = sorted(set(g("kanal_bilgisi.gecikme_tarama_adim")) | {GECIKME_ADIM})
ekle("Ölçüm gecikmesi",
     f"{s(v0 * adim_ms)} ms ({diger([v * adim_ms for v in gecikmeler], v0 * adim_ms, 'ms', 4)})",
     f"Temel testlerde gecikme yoktur. Gerçekçi durum {s(GECIKME_ADIM * adim_ms, 4)} ms'dir ve ayrıca test edilmiştir",
     KABUL)
gt = g("stres_testi.guclu_turbulans")
ekle("Güçlü türbülans testi (Gamma-Gamma α; β)", f"{s(gt['alfa'])}; {s(gt['beta'])}",
     "Almohamad vd. (2025). Yalnızca dayanıklılık testinde kullanılmıştır", KAYNAK)

grup("F. Karar eşikleri")
ekle("Kesinti eşiği", f"{s(g('esikler.kesinti_dB'))} dB", "Ben Yahia vd. (2022)", KAYNAK)
ekle("Tek eşik için denenen değerler", lst(g("esikler.tek_esik_tarama_dB"), "dB"),
     "Shah vd. (2021): 5 ve 8 dB. Bithas vd. (2024): 5 dB", SECILDI)
ekle("Çift eşik için denenen değerler",
     f"alt eşik {lst(g('esikler.alt_esik_tarama_dB'), 'dB')}, eşikler arası fark {lst(g('esikler.bant_tarama_dB'), 'dB')}",
     "Alt eşik değerleri tek eşik için denenenlerle aynıdır", TASARIM)
ekle("Eşik seçim kuralı", f"kesinti olasılığı en iyi tek eşiğin en fazla {s(ESIK['kural_tolerans'])} katı olanlar "
     "arasından en az hat değişimi yapan", "Seçim yalnızca bu iş için ayrılan seed ile yapılmıştır", TASARIM)
ekle("Seçilen tek eşik ve çift eşik",
     f"{s(ESIK['tek_dB'])} dB; {s(ESIK['alt_dB'])}/{s(ESIK['ust_dB'])} dB", "Eşik seçim kuralının sonucudur", TASARIM)
ekle("Büyük veri modunda çift eşik", f"{s(GENIS_ESIK['alt_dB'])}/{s(GENIS_ESIK['ust_dB'])} dB",
     "Hat değişimini azaltmak için geniş aralık seçilmiştir", TASARIM)
v0 = g("esikler.gecis_kaybi_adim")
ekle("Hat değişiminde sinyal kaybı (hat düzeyi)",
     f"{s(v0 * adim_ms)} ms ({diger([v * adim_ms for v in (0, 1, 5)], v0 * adim_ms, 'ms')})",
     "Ana sonuçlarda kayıp yoktur, etkisi ayrıca test edilmiştir", KABUL)

grup("G. Dinleyici ve gizlilik")
v0 = g("dinleme.fark_dB")
ekle("Dinleyicinin yer istasyonuna göre sinyal farkı",
     f"{s(v0)} dB düşük ({diger(g('dinleme.fark_tarama_dB'), v0, 'dB')}; optik hatta 20 dB; optik hat dinlenemez)",
     "Song vd. (2024), Bölüm 4", KAYNAK)
ekle("Dinleyicinin RF sönümleme parametresi", s(g("dinleme.dinleyici_rf_m")), "Song vd. (2024)", KAYNAK)
v0 = g("dinleme.Rs_bit_s_Hz")
ekle("Hedeflenen gizli veri hızı (Rs)", f"{s(v0)} bit/s/Hz ({diger(g('dinleme.Rs_tarama_bit_s_Hz'), v0, 'bit/s/Hz')})",
     "Song vd. (2024): 1,1 nat/s/Hz; Erdoğan vd. (2022); Lei vd. (2018)", KAYNAK)
ekle("Dinleyici türü", "iş birlikli, iki sinyali MRC ile birleştirir (iş birliksiz)" if g("dinleme.isbirlikli")
     else "iş birliksiz (iş birlikli)", "Song vd. (2024)", KAYNAK)
v0 = g("dinleme.gizlilik_payi_eps")
ekle("Gizlilik payı (ε)", f"%{s(v0 * 100)} "
     f"({'; '.join('pay yok' if v >= 1 else '%' + s(v * 100) for v in g('dinleme.gizlilik_payi_tarama') if v != v0)})",
     f"Kabul edilen bir anda gizliliğin en az %{s(100 - v0 * 100)} olasılıkla sağlanması hedeflenmiştir. "
     "Eşik Denklem 5 ile hesaplanır (Wang vd., 2019)", TASARIM)
secim = SONUC_KLASORU / "S10" / "S10_pay_secimi.csv"
secilen = ""
if secim.exists():
    pay = pd.read_csv(secim)
    secilen = f"; seçilen {s(int(pay.loc[pay['A_acikta_orani'].idxmin(), 'pay_dB']))} dB"
ekle("Güvenlik payı (gizlilik eşiğine eklenen)", f"{PAYLAR_DB[0]} dB ({PAYLAR_DB[1]}–{PAYLAR_DB[-1]} dB{secilen})",
     f"Yalnızca {s(GECIKME_ADIM * adim_ms, 4)} ms ölçüm gecikmesi testlerinde kullanılmıştır. Sonuçlardan ayrı "
     f"{len(SECIM_HAT_SEEDLERI)} hat ve {len(SECIM_SISTEM_SEEDLERI)} sistem düzeyi seed ile seçilmiştir", TASARIM)

grup("H. Karıştırma saldırısı ve dedektör (hat düzeyi testleri, kısa saldırılar)")
v0 = g("karistirma.JNR_dB")
ekle("Saldırı gücü (JNR)", f"{s(v0)} dB ({diger(g('karistirma.JNR_tarama_dB'), v0, 'dB')})", BULUNAMADI, SENARYO)
pb, pd_ = g("karistirma.baslama_olasiligi"), g("karistirma.devam_olasiligi")
ekle("Saldırının başlama olasılığı (adım başına)", f"{s(pb)} (ortalama {s(adim_ms / pb)} ms'de bir)", BULUNAMADI, SENARYO)
ekle("Saldırının sürme olasılığı (adım başına)", f"{s(pd_)} (ortalama süre {s(adim_ms / (1 - pd_), 0)} ms)",
     BULUNAMADI, SENARYO)
v0 = g("karistirma.pencere_ornek")
ekle("AGC ölçüm penceresi", f"{s(v0)} örnek", f"{s(v0 * adim_ms)} ms'lik ölçüme karşılık gelir", TASARIM)
v0 = g("karistirma.yanlis_alarm")
ekle("Dedektörün yanlış alarm oranı", f"%{s(v0 * 100)}",
     "Eşik, Zeng vd. (2026) çalışmasındaki yaklaşımla hesaplanmıştır", TASARIM)
ekle("Saniyelik saldırı kararı",
     f"bir saniyedeki alarm payı %{s(g('karistirma.saniye_karar_esigi') * 100)}'u aşarsa saldırı var sayılır",
     f"%{s(v0 * 100)} olan yanlış alarm oranının üzerinde seçilmiştir", TASARIM)

grup("I. Tekrar (hat düzeyi)")
g("tekrar.ayar_tohumu")
ekle("Eşik seçiminde kullanılan seed sayısı", "1", "Sonuçların üretildiği seed'lerden ayrıdır", TASARIM)
ekle("Hat düzeyi testlerinde ve hat başarım tablosunda seed sayısı",
     f"{len(g('tekrar.dogrulama_tohumlari'))}; {len(HAT_SEEDLERI)}",
     f"Hat başarım tablosu başka {len(YENI_TOHUMLAR)} seed ile yeniden üretilerek kontrol edilmiştir", TASARIM)

grup("J. Sistem düzeyi: zaman ve tekrar")
ekle("Sistem düzeyi zaman adımı ve simülasyon süresi", f"{s(g('sistem.adim_s'))} s; {s(g('sistem.sure_gun'))} gün",
     "Hava ve saldırı olaylarının süreleri dakikalar ve saatler düzeyindedir", TASARIM)
ekle("Sistem düzeyinde seed sayısı", s(len(g("sistem.tohumlar"))),
     "Bütün yöntemler aynı olaylarla karşılaştırılmıştır", TASARIM)

grup("K. Uydu geçişi ve lazer bağlantısı")
ekle("Günlük geçiş sayısı", s(g("sistem.gecis.gunluk_sayi")) + ", başlangıç zamanları rastgele",
     "Kurahara (2018), Tablo 6: 40° enlemde haftada 33 geçiş", KAYNAK)
v0 = g("sistem.gecis.sure_dk")
ekle("Geçiş süresi", f"{s(v0)} dk ({diger(g('sistem.gecis.sure_tarama_dk'), v0, 'dk')})",
     "Kurahara (2018), Tablo 6: 33 geçişte 331 dk. Vasisht ve Chandra (2020): 7–10 dk", KAYNAK)
ekle("Uydu–HAPS optik hız", f"{s(g('sistem.gecis.uydu_haps_hizi_Gbps'))} Gbit/s",
     "Schieler vd. (2023). Yörüngede 100 ve 200 Gbit/s hıza ulaşılmıştır", KAYNAK)
v0 = g("sistem.hizalama.sure_s")
ekle("Lazer hizalama süresi", f"{s(v0)} s ({diger(g('sistem.hizalama.sure_tarama_s'), v0, 's')})",
     "Wang vd. (2025): 0,908 s. Gerard vd. (2025): 30–60 s. 100 s, bu aralığın üstünde bir değer olarak denenmiştir",
     SECILDI)
v0 = g("sistem.hizalama.mod_gecis_kesintisi_s")
ekle("Mod değişim kesintisi", f"{s(v0)} s ({diger(g('sistem.hizalama.mod_gecis_tarama_s'), v0, 's')})", BULUNAMADI, KABUL)

grup("L. Veri yükü ve görev modları")
v0 = g("sistem.yuk.buyuk_TB_gun")
ekle("Büyük veri", f"günde {s(v0)} TB ({diger(g('sistem.yuk.buyuk_tarama_TB_gun'), v0, 'TB')})",
     "U.S. Geological Survey (2026): günde yaklaşık 1 TB. Vasisht ve Chandra (2020): günde 100 GB. "
     "Schieler vd. (2023): tek geçişte 4,8 TB", KAYNAK)
v0 = g("sistem.yuk.kritik_kbps")
ekle("Kritik veri (telemetri)", f"{s(v0)} kbit/s ({diger(g('sistem.yuk.kritik_tarama_kbps'), v0, 'kbit/s')})",
     "Modenini ve Ripani (2023). Telemetri hızı kbit/s ile Mbit/s arasındadır, Sentinel-1 telemetrisi 2 Mbit/s'dir",
     SECILDI)


def sure(v):
    """Saniye cinsinden süreyi 60 s ve üstünde dakika olarak yazar."""
    return "sonsuz" if math.isinf(v) else (f"{s(v / 60)} dk" if v >= 60 else f"{s(v)} s")


# Simülasyon kodundaki "Kritik komut" modu raporda "En yüksek güvenlik" adıyla geçer
MOD_ADI = {"Kritik komut": "En yüksek güvenlik"}
ekle("Azami bekleme süresi (W), Dengeli mod", sure(g("sistem.yuk.kritik_azami_bekleme_s")),
     "Güvenlik ile bekleme süresi arasında denge için seçilmiştir", TASARIM)
ekle("Diğer görev modlarında W",
     "; ".join(f"{MOD_ADI.get(ad, ad)} {sure(m['azami_bekleme_s'])}" for ad, m in MODLAR.items() if "Dengeli" not in ad),
     "Tablo 3'teki görev amaçlarına göre seçilmiştir", TASARIM)
sn = [v for v in BEKLEME if v < 60]
dk = [v / 60 for v in BEKLEME if 60 <= v < math.inf]
ekle("W için denenen değerler", f"{lst(sn, 's')}; {lst(dk, 'dk')}; sonsuz",
     "Güvenlik ile bekleme süresi arasındaki dengeyi incelemek için seçilmiştir", TASARIM)

grup("M. Hava süreci")
p = g("sistem.hava.olasilik")
ekle("Hava durumlarının zaman payı", "; ".join(f"{adlar[k]} %{s(v * 100, 0)}" for k, v in p.items()),
     "Yere göre değiştiği için senaryo olarak belirlenmiştir", SENARYO)
o = g("sistem.hava.ortalama_sure_dk")
ekle("Açık hava ve pus olaylarının ortalama süresi", f"açık {s(o['acik'])} dk; pus {s(o['pus'])} dk",
     f"{BULUNAMADI}. Bütün olay süreleri üstel dağılımlıdır", SENARYO)
ekle("Yağmur olaylarının ortalama süresi", f"orta {s(o['orta_yagmur'])} dk; şiddetli {s(o['siddetli_yagmur'])} dk",
     "Goldhirsh (1993). Kaynakta süreler dakikalar düzeyindedir", SECILDI)
sis = (f"hafif ve orta sis {s(o['hafif_sis'])} dk" if o["hafif_sis"] == o["orta_sis"]
       else f"hafif sis {s(o['hafif_sis'])} dk; orta sis {s(o['orta_sis'])} dk")
ekle("Sis olaylarının ortalama süresi", f"{sis} (≈{s(o['hafif_sis'] / 60, 0)} sa)",
     "Zoldoš ve Jurković (2016), Tablo 2'deki süre dağılımından hesaplanmıştır", TURETILMIS)
v0 = g("sistem.hava.sure_carpani")
ekle("Olay süresi çarpanı", f"{s(v0)} ({diger(g('sistem.hava.sure_carpani_tarama'), v0)})",
     "Süre belirsizliğinin etkisini test etmek için seçilmiştir", TASARIM)

grup("N. Hava tahmini ve planlayıcı")
v0 = g("sistem.tahmin.dogruluk")
ekle("Hava tahmini doğruluğu", f"%{s(v0 * 100, 0)} "
     f"({'; '.join('%' + s(v * 100, 0) for v in g('sistem.tahmin.dogruluk_tarama') if v != v0)})",
     "Phuchortham ve Sabit (2025). Aktarılan değer, bir dakika sonrasının sinyal gücünü tahmin eden bir çalışmanın "
     "doğruluğudur", KAYNAK)
v0 = g("sistem.tahmin.asgari_pencere_s")
ekle("Optik hatta dönüş için asgari kullanım süresi", f"{s(v0)} s ({diger(DEGERLER, v0, 's')})",
     "Kısa süreli dönüşleri önlemek için seçilmiştir", TASARIM)

grup("O. Karıştırma saldırısı (sistem düzeyi)")
ekle("Saldırısız ve saldırılı dönemlerin ortalama süresi",
     f"{s(g('sistem.saldiri.ortalama_kapali_saat'))} sa; {s(g('sistem.saldiri.ortalama_acik_dk'))} dk",
     f"{BULUNAMADI}. Süreler üstel dağılımlıdır. Karıştırma, saldırı dönemi boyunca kesintisizdir", SENARYO)
ekle("Saldırı gücü (JNR)", f"{s(g('sistem.saldiri.JNR_dB'))} dB (20 dB)", "Hat düzeyindeki değerle aynıdır", SENARYO)

grup("P. Trafik yönlendirici ve bilgi modeli")
bm = g("sistem.bilgi.model")
ekle("Trafik yönlendiricinin bilgi modeli",
     {"gercekci": "dinleyicinin yalnızca istatistiği bilinir (ideal; bilgisiz)"}.get(bm, bm),
     "Ai vd. (2019). Sessiz dinleyicinin anlık sinyali bilinemez", KABUL)
v0 = g("sistem.bilgi.algilama_gecikmesi_s")
ekle("Saldırının algılanma gecikmesi", f"{s(v0)} s ({diger(g('sistem.bilgi.algilama_gecikmesi_tarama_s'), v0, 's')})",
     BULUNAMADI, KABUL)
ra = g("sistem.bilgi.risk_agirligi")
ekle("Kritik verinin bir saniye içindeki anlara dağılımı", {"zaman": "eşit (hızla orantılı)"}.get(ra, ra),
     "Etkisi ayrıca test edilmiştir", KABUL)


def yapraklar(d, on=""):
    for k, v in d.items():
        y = f"{on}.{k}" if on else k
        if isinstance(v, dict):
            yield from yapraklar(v, y)
        else:
            yield y


eksik = sorted(set(yapraklar(A)) - KULLANILAN - KULLANILMAYAN)
if eksik:
    raise SystemExit("Ek 1'de yer almayan parametreler var: " + ", ".join(eksik))

tur_say = {}
for r in satirlar:
    if r[3]:
        tur_say[r[3]] = tur_say.get(r[3], 0) + 1

md = ["# Ek 1. Simülasyonda kullanılan bütün parametreler ve kaynakları", "",
      "Parantez içindeki değerler, test edilen diğer değerlerdir. Senaryo parametresi test ortamını tanımlar. "
      "Tasarım parametresi sistemi kuranın seçtiği bir ayardır. Model kabulü, modeli sadeleştirmek için yapılan "
      "bilinçli bir kabuldür.", "",
      "Bu tablo `deneyler/ek1_parametre_tablosu.py` tarafından ayar dosyasından üretilir.", "",
      "| Parametre | Değer (test edilen diğer değerler) | Kaynak ya da gerekçe | Tür |",
      "|---|---|---|---|"]
md += ["| " + " | ".join(r) + " |" for r in satirlar]
cikti = SONUC_KLASORU / "Ek1_parametre_tablosu.md"
cikti.write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"{len([r for r in satirlar if r[3]])} parametre satırı yazıldı: {cikti}")
print("Türlere göre:", tur_say)
