import json
import math
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

from src.ayarlar import ayar_oku, SONUC_KLASORU
from src.butce import rf_bant_genisligi
from deneyler.S1_hat_tablosu import GENIS_ESIK
from deneyler.S3_gorev_modlari import BEKLEME, MODLAR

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
        t = f"{x:,}".replace(",", " ")
        return (t if abs(x) >= 10000 else str(x)).replace("-", "−")
    t = repr(x)
    if "e" in t:
        m, e = f"{x:.4g}".split("e")
        return f"{m.replace('.', ',')} × 10^{int(e)}"
    return t.replace(".", ",").replace("-", "−")


def lst(xs, birim=""):
    return "; ".join(s(v) for v in xs) + (f" {birim}" if birim else "")


def ust(t):
    ust_k = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    while "10^" in t:
        i = t.index("10^") + 3
        j = i
        while j < len(t) and (t[j].isdigit() or t[j] == "-"):
            j += 1
        t = t[:i - 1] + t[i:j].translate(ust_k) + t[j:]
    return t


S = A["sistem"]
adim_ms = g("zaman.adim_ms")
satirlar = []


def grup(ad):
    satirlar.append((f"**{ad}**", "", "", ""))


def ekle(ad, deger, kaynak, tur):
    satirlar.append((ad, ust(deger), kaynak, tur))


BITHAS = "Bithas vd. (2024), Tablo 1"

grup("A. Geometri")
ekle("HAPS yüksekliği", f"{s(g('geometri.haps_yukseklik_m') / 1000)} km", BITHAS, "Kaynak")
ekle("Yer istasyonu yüksekliği", f"{s(g('geometri.yer_yukseklik_m'))} m", BITHAS, "Kaynak")
ekle("Zenit (tepe) açısı", f"{s(g('geometri.tepe_acisi_derece'))}°", f"{BITHAS}; Ben Yahia vd. (2022)", "Kaynak")

grup("B. Optik (FSO) hat")
ekle("Dalga boyu", f"{s(g('fso.dalga_boyu_m') * 1e9, 0)} nm", BITHAS, "Kaynak")
ekle("Verici çıkış gücü", f"{s(g('fso.verici_gucu_dBm'))} dBm", BITHAS, "Kaynak")
ekle("Verici / alıcı kazancı", f"{s(g('fso.verici_kazanc_dB'))} dB / {s(g('fso.alici_kazanc_dB'))} dB", BITHAS, "Kaynak")
ekle("Dönüşüm verimi (η)", s(g("fso.eta")), BITHAS, "Kaynak")
ekle("Alıcı gürültü varyansı", s(g("fso.gurultu_varyansi")), f"{BITHAS} (birimi kaynakta verilmemiştir)", "Kaynak")
ekle("Yönlendirme hatası katsayısı (ζ)", s(g("fso.zeta")), BITHAS, "Kaynak")
ekle("Verici hüzme yarıçapı (W₀); odak uzaklığı (F₀)",
     f"{s(g('fso.W0_m') * 100)} cm; {s(g('fso.F0_m'))}", BITHAS, "Kaynak")
ekle("Rüzgâr hızı", f"{s(g('fso.ruzgar_m_s'))} m/s",
     f"{BITHAS} (kaynaktaki \"4 Lm/s\" yazım hatası olarak okunmuştur)", "Kaynak")
ekle("Yer seviyesinde kırılma indisi yapı sabiti (C_n²(0))", f"{s(g('fso.cn2_0'))} m^-2/3".replace("^-2/3", "⁻²ᐟ³"),
     "Bithas vd. (2024), Denklem 11", "Kaynak")
ekle("Alıcı açıklık yarıçapı", f"{s(g('fso.aciklik_yaricapi_m') * 100)} cm",
     "Shah vd. (2021), Tablo 1 (Bithas vd. (2024)'te verilmemiştir)", "Kaynak")
ekle("Algılama türü", f"yoğunluk modülasyonu, doğrudan algılama (b = {s(g('fso.algilama_b'))})",
     "Bithas vd. (2024), Denklem 5–6", "Kaynak")
ekle("Optik bant genişliği", f"{s(g('fso.bant_genisligi_Hz') / 1e9)} GHz",
     "Li vd. (2024), Tablo 3", "Kaynak (farklı bir sistemden)")

grup("C. RF hat")
ekle("Frekans", f"≈{s(3e8 / g('rf.dalga_boyu_m') / 1e9, 1)} GHz (dalga boyu {s(g('rf.dalga_boyu_m'))} m)", BITHAS, "Kaynak")
ekle("Verici çıkış gücü", f"{s(g('rf.verici_gucu_dBm'))} dBm", BITHAS, "Kaynak")
ekle("Verici / alıcı kazancı", f"{s(g('rf.verici_kazanc_dB'))} dB / {s(g('rf.alici_kazanc_dB'))} dB", BITHAS, "Kaynak")
ekle("Gürültü gücü (N₀)", f"{s(g('rf.gurultu_dBm'))} dBm", BITHAS, "Kaynak")
ekle("Yol kaybı üssü", s(g("rf.yol_kaybi_ussu")), BITHAS, "Kaynak")
ekle("Sönümleme parametreleri (m₁; m₂)", f"{s(g('rf.m1'))}; {s(g('rf.m2'))}", BITHAS, "Kaynak")
ekle("Gölgeleme parametreleri (α₁; α₂)", f"{s(g('rf.a1'))}; {s(g('rf.a2'))}", BITHAS, "Kaynak")
ekle("RF bant genişliği", f"≈{s(rf_bant_genisligi(A) / 1e6, 1)} MHz",
     "N₀ = −174 + 10·log₁₀B bağıntısından; gürültü faktörü 0 dB ve 290 K varsayılmıştır", "Türetilmiş")
ekle("RF hattında yağmur zayıflaması", "0 dB",
     "1,9 GHz'te ihmal edilebilir kabul edilmiştir", "Varsayım")

grup("D. Hava ve optik zayıflama")
z = g("hava.zayiflama_dB_km")
adlar = {"acik": "açık", "pus": "pus", "orta_yagmur": "orta yağmur", "siddetli_yagmur": "şiddetli yağmur",
         "hafif_sis": "hafif sis", "orta_sis": "orta sis"}
ekle("Havaya bağlı optik zayıflama", "; ".join(f"{adlar[k]} {s(v)}" for k, v in z.items()) + " dB/km",
     "Li vd. (2024), Tablo 4", "Kaynak")
ekle("Hava katmanı kalınlığı",
     f"{s(g('hava.katman_kalinligi_km'))} km ({lst(g('hava.katman_kalinligi_tarama_km'), 'km')})",
     "Shah vd. (2021): aerosoller ilk 1–2 km'de yoğunlaşır", "Varsayım")

grup("E. Kanalın zaman yapısı ve ölçüm")
ekle("Hat düzeyi zaman adımı", f"{s(adim_ms)} ms", "Kanal değişim süresinin alt sınırı", "Varsayım")
ekle("Kanal değişim (uyum) süresi",
     f"{s(g('zaman.uyum_suresi_ms'))} ms ({lst(g('zaman.uyum_suresi_tarama_ms'), 'ms')})",
     "Khalighi ve Uysal (2014): tipik olarak 0,1–10 ms", "Kaynak")
n = g("zaman.adim_sayisi")
ekle("Bir hat düzeyi koşusunun uzunluğu", f"{s(n)} adım (= {s(n * adim_ms / 1000)} s)", "Bu çalışma", "Bu çalışma")
ekle("Kanal ölçüm doğruluğu (ρ)", f"{s(g('kanal_bilgisi.rho'))} ({lst(g('kanal_bilgisi.rho_tarama'))})",
     "Lei vd. (2018): ρ = 0,5", "Kaynak")
ekle("Ölçüm gecikmesi", f"{s(g('kanal_bilgisi.gecikme_adim') * adim_ms)} ms "
     f"({lst([v * adim_ms for v in g('kanal_bilgisi.gecikme_tarama_adim')], 'ms')})", "Bu çalışma", "Bu çalışma")
gt = g("stres_testi.guclu_turbulans")
ekle("Güçlü türbülans stres testi (Gamma-Gamma α; β)", f"{s(gt['alfa'])}; {s(gt['beta'])}",
     "Almohamad vd. (2025); bu geometride fiziksel olarak oluşmaz, yalnızca dayanıklılık testi", "Kaynak")

grup("F. Karar eşikleri")
ekle("Kesinti eşiği", f"{s(g('esikler.kesinti_dB'))} dB", "Ben Yahia vd. (2022)", "Kaynak")
ekle("Tek eşik taraması", lst(g("esikler.tek_esik_tarama_dB"), "dB"),
     "Shah vd. (2021): 5 ve 8 dB; Bithas vd. (2024): 5 dB", "Kaynak (aralık)")
ekle("Çift eşik taraması: alt eşik; eşikler arası fark",
     f"{lst(g('esikler.alt_esik_tarama_dB'), 'dB')}; {lst(g('esikler.bant_tarama_dB'), 'dB')}", "Bu çalışma", "Bu çalışma")
ekle("Eşik seçim kuralı", f"kesinti olasılığı en iyi tek eşiğin en fazla {s(ESIK['kural_tolerans'])} katı olanlar "
     "arasından en az hat değişimi yapan", "Bu çalışma (yalnızca seed 1 ile)", "Bu çalışma")
ekle("Seçilen tek eşik; çift eşik (alt/üst)",
     f"{s(ESIK['tek_dB'])} dB; {s(ESIK['alt_dB'])}/{s(ESIK['ust_dB'])} dB", "Bu çalışma (eşik taraması sonucu)", "Bu çalışma")
ekle("Büyük veri modunda çift eşik (alt/üst)", f"{s(GENIS_ESIK['alt_dB'])}/{s(GENIS_ESIK['ust_dB'])} dB",
     "Bu çalışma", "Bu çalışma")
ekle("Hat değişiminde sinyal kaybı (hat düzeyi)",
     f"{s(g('esikler.gecis_kaybi_adim') * adim_ms)} ms ({lst([v * adim_ms for v in (0, 1, 5)], 'ms')})",
     "Kaynakta bulunmadığı için taranmıştır", "Varsayım")

grup("G. Dinleyici ve gizlilik")
ekle("Dinleyicinin sinyal düzeyi farkı", f"{s(g('dinleme.fark_dB'))} dB ({lst(g('dinleme.fark_tarama_dB'), 'dB')})",
     "Song vd. (2024), Bölüm 4 (durum 1 ve 2)", "Kaynak")
ekle("Dinleyicinin RF sönümleme parametresi", s(g("dinleme.dinleyici_rf_m")), "Song vd. (2024)", "Kaynak")
ekle("Asgari gizlilik hızı (R_s)",
     f"{s(g('dinleme.Rs_bit_s_Hz'))} bit/s/Hz ({lst(g('dinleme.Rs_tarama_bit_s_Hz'), 'bit/s/Hz')})",
     "Song vd. (2024): 1,1 nat/s/Hz; Erdogan vd. (2022); Lei vd. (2018)", "Kaynak")
ekle("Dinleyici türü", "işbirlikli, sinyalleri MRC ile birleştirir" if g("dinleme.isbirlikli") else "işbirliksiz",
     "Song vd. (2024); işbirliksiz dinleyici de denenmiştir", "Kaynak")

ekle("Gizlilik payı (ε): kritik veri için kabul edilen anların seçimi",
     f"%{s(g('dinleme.gizlilik_payi_eps') * 100)} "
     f"({'; '.join('pay yok' if v >= 1 else '%' + s(v * 100) for v in g('dinleme.gizlilik_payi_tarama'))})",
     "Kritik veri, ölçülen meşru SNR, dinleyicinin SNR'sinin 1 − ε olasılıkla altında kalacağı değerden "
     "C_s ≥ R_s koşuluyla türetilen eşiğin üstündeyken gönderilir; dinleyicinin yalnızca istatistiği bilinir",
     "Bu çalışma")

grup("H. Karıştırma saldırısı ve dedektör (hat düzeyi)")
ekle("Saldırı gücü (JNR)", f"{s(g('karistirma.JNR_dB'))} dB ({lst(g('karistirma.JNR_tarama_dB'), 'dB')})",
     "Kaynaklarda sayısal değer bulunamamıştır", "Varsayım")
pb, pd_ = g("karistirma.baslama_olasiligi"), g("karistirma.devam_olasiligi")
ekle("Saldırının başlama olasılığı (adım başına)", f"{s(pb)} (ortalama {s(adim_ms / pb)} ms'de bir)", "—", "Varsayım")
ekle("Saldırının sürme olasılığı (adım başına)", f"{s(pd_)} (ortalama süre {s(adim_ms / (1 - pd_), 0)} ms)", "—", "Varsayım")
ekle("AGC ölçüm penceresi", f"{s(g('karistirma.pencere_ornek'))} örnek", "—", "Varsayım")
ekle("Dedektörün yanlış alarm oranı", s(g("karistirma.yanlis_alarm")),
     "Eşik Zeng vd. (2026), Denklem 5a–5b yaklaşımıyla hesaplanır; oran varsayımdır", "Varsayım")
ekle("Trafik yönlendiricinin saniye ölçeğindeki saldırı kararı",
     f"bir saniyedeki alarm payı %{s(g('karistirma.saniye_karar_esigi') * 100)}'u aşarsa saldırı",
     "—", "Varsayım")

grup("I. Tekrar (hat düzeyi)")
ekle("Eşik ayarı seed'i", s(g("tekrar.ayar_tohumu")), "Bu çalışma", "Bu çalışma")
dt_ = g("tekrar.dogrulama_tohumlari")
ekle("Hat düzeyi testlerinin seed'leri", f"{dt_[0]}–{dt_[-1]} ({len(dt_)} seed); sistem düzeyine aktarılan "
     "hat başarım tablosu: 2–4 (3 seed)", "Bu çalışma", "Bu çalışma")

grup("J. Sistem düzeyi: zaman ve tekrar")
t = g("sistem.tohumlar")
ekle("Zaman adımı; simülasyon süresi", f"{s(g('sistem.adim_s'))} s; {s(g('sistem.sure_gun'))} gün", "Bu çalışma", "Bu çalışma")
ekle("Seed'ler", f"{t[0]}–{t[-1]} ({len(t)} seed)", "Bu çalışma", "Bu çalışma")

grup("K. Uydu geçişi ve lazer bağlantısı")
ekle("Günlük geçiş sayısı", s(g("sistem.gecis.gunluk_sayi")) + " (her gün; başlangıçlar gün içinde rastgele, çakışmasız)",
     "Kurahara (2018), Tablo 6: 40° enlemde haftada 33 geçiş; SpaceNexus (t.y.): günde 4–6", "Kaynak")
ekle("Geçiş süresi", f"{s(g('sistem.gecis.sure_dk'))} dk ({lst(g('sistem.gecis.sure_tarama_dk'), 'dk')})",
     "Kurahara (2018), Tablo 6: 331 dk / 33 geçiş; European Space Agency (2015); SpaceNexus (t.y.): 5–7 dk; "
     "Vasisht ve Chandra (2020): 7–10 dk", "Kaynak")
ekle("Uydu–HAPS optik hız", f"{s(g('sistem.gecis.uydu_haps_hizi_Gbps'))} Gbit/s",
     "Schieler vd. (2023): yörüngede 100 ve 200 Gbit/s", "Kaynak")
ekle("Lazer hizalama süresi (HAPS–yer; her geçişin başında uydu–HAPS)",
     f"{s(g('sistem.hizalama.sure_s'))} s ({lst(g('sistem.hizalama.sure_tarama_s'), 's')})",
     "Aralık: Wang vd. (2025): 0,908 s; Gerard vd. (2025): 30–60 s; Stanford Student Space Initiative (2016): ≈100 s",
     "Varsayım")
ekle("Mod değişim kesintisi (radyo ↔ hibrit mod)",
     f"{s(g('sistem.hizalama.mod_gecis_kesintisi_s'))} s ({lst(g('sistem.hizalama.mod_gecis_tarama_s'), 's')})",
     "—", "Varsayım")

grup("L. Veri yükü ve görev modları")
ekle("Büyük veri", f"{s(g('sistem.yuk.buyuk_TB_gun'))} TB/gün ({lst(g('sistem.yuk.buyuk_tarama_TB_gun'), 'TB/gün')})",
     "U.S. Geological Survey (2026); Airbus (2024); Vasisht ve Chandra (2020): 100 GB/gün; "
     "Schieler vd. (2023): tek geçişte 4,8 TB", "Kaynak")
ekle("Kritik veri", f"{s(g('sistem.yuk.kritik_kbps'))} kbit/s ({lst(g('sistem.yuk.kritik_tarama_kbps'), 'kbit/s')})",
     "Modenini ve Ripani (2023): Sentinel-1 komut 64 kbps, telemetri 2 Mbps; komut hızları kbps hatta bps", "Kaynak")
W = {ad: m["azami_bekleme_s"] for ad, m in MODLAR.items()}
ekle("Azami bekleme süresi (W), temel değer", f"{s(g('sistem.yuk.kritik_azami_bekleme_s'))} s", "—", "Varsayım")
ekle("Görev modlarında W", "; ".join(f"{ad.replace(' (temel)', '')} {s(v)}" + ("" if math.isinf(v) else " s")
                                     for ad, v in W.items()), "Bu çalışma (Tablo 3)", "Bu çalışma")
ekle("Ödünleşim eğrisinde W", lst(BEKLEME, "s").replace("sonsuz s", "sonsuz"), "Bu çalışma", "Bu çalışma")

grup("M. Hava süreci")
p = g("sistem.hava.olasilik")
ekle("Hava durumlarının zaman payı", "; ".join(f"{adlar[k]} %{s(v * 100, 0)}" for k, v in p.items()),
     "Kaynaklarda yer bazlı bulunamamıştır", "Varsayım")
o = g("sistem.hava.ortalama_sure_dk")
ekle("Açık hava ve pus olaylarının ortalama süresi (bütün olay süreleri üstel dağılımlı)", f"açık {s(o['acik'])} dk; pus {s(o['pus'])} dk", "—", "Varsayım")
ekle("Yağmur olaylarının ortalama süresi", f"orta {s(o['orta_yagmur'])} dk; şiddetli {s(o['siddetli_yagmur'])} dk",
     "Goldhirsh (1993): yağmur süreleri dakikalar mertebesinde; sayılar varsayımdır", "Varsayım")
ekle("Sis olaylarının ortalama süresi", f"hafif {s(o['hafif_sis'])} dk; orta {s(o['orta_sis'])} dk (≈7 sa)",
     "Zoldoš ve Jurković (2016), Tablo 2'deki sis olaylarının süre dağılımından hesaplanmıştır; "
     "iki sis düzeyi için aynı süre kullanılmıştır", "Türetilmiş")
ekle("Olay süresi çarpanı", f"{s(g('sistem.hava.sure_carpani'))} ({lst(g('sistem.hava.sure_carpani_tarama'))})",
     "Belirsizlik taraması: bütün süreler 4 kat kısa / uzun", "Bu çalışma")

grup("N. Hava tahmini ve planlayıcı")
ekle("Tahmin doğruluğu", f"%{s(g('sistem.tahmin.dogruluk') * 100, 0)} "
     f"({'; '.join('%' + s(v * 100, 0) for v in g('sistem.tahmin.dogruluk_tarama'))})",
     "Phuchortham ve Sabit (2025)'in aktardığı 1 dakikalık sinyal gücü tahmininin doğruluğu", "Vekil değer")
ekle("Optiğe dönüş için asgari kullanım süresi", f"{s(g('sistem.tahmin.asgari_pencere_s'))} s (0; 30; 60; 120; 300 s)",
     "Ayrı duyarlılık testiyle taranmıştır (deneyler/S6_planlayici_esigi.py)", "Varsayım")

grup("O. Karıştırma saldırısı (sistem düzeyi)")
ekle("Saldırısız ve saldırı dönemlerinin ortalama süresi (üstel dağılımlı, birbirini izleyen)",
     f"{s(g('sistem.saldiri.ortalama_kapali_saat'))} sa; {s(g('sistem.saldiri.ortalama_acik_dk'))} dk", "—", "Varsayım")
ekle("Saldırı gücü (JNR)", f"{s(g('sistem.saldiri.JNR_dB'))} dB (20 dB ile de denenmiştir)", "Hat düzeyi ile aynı", "Varsayım")


grup("P. Trafik yönlendiricinin bilgi modeli (sistem düzeyi)")
bm = g("sistem.bilgi.model")
ekle("Bilgi modeli", {"gercekci": "gerçekçi: dinleyicinin yalnızca istatistiği bilinir (ideal ve bilgisiz "
                                  "modellerle de denenmiştir)"}.get(bm, bm),
     "Ayrı kontrolle karşılaştırılmıştır (deneyler/S7_bilgi_modeli.py)", "Bu çalışma")
ekle("Saldırının trafik yönlendiricide algılanma gecikmesi",
     f"{s(g('sistem.bilgi.algilama_gecikmesi_s'))} s ({lst(g('sistem.bilgi.algilama_gecikmesi_tarama_s'), 's')})",
     "—", "Varsayım")
ekle("Güvensiz payın ağırlıklandırılması", {"zaman": "zaman (veri miktarıyla da denenmiştir)"}.get(
     g("sistem.bilgi.risk_agirligi"), g("sistem.bilgi.risk_agirligi")),
     "Ayrı kontrolle karşılaştırılmıştır (deneyler/S5_guvenli_kapasite_kontrolu.py)", "Bu çalışma")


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
        tur_say[r[3].split(" (")[0]] = tur_say.get(r[3].split(" (")[0], 0) + 1

md = ["# Ek 1. Simülasyon parametrelerinin tamamı ve kaynakları", "",
      "Bu tablodaki değerler, simülasyon yazılımının ayar dosyasından (config/parametreler.yaml) ve eşik taraması "
      "sonucundan (sonuclar/secilen_esikler.json) bir betikle (deneyler/ek1_parametre_tablosu.py) doğrudan "
      "okunarak oluşturulmuştur; elle yazılmamıştır. Betik, ayar dosyasındaki her parametrenin tabloda yer aldığını "
      "denetler. Parantez içindeki değerler duyarlılık analizinde taranan değerlerdir. \"Tür\" sütunu değerin "
      "nereden geldiğini gösterir: Kaynak (bir yayından alınmış), Türetilmiş (kaynak değerlerden hesaplanmış), "
      "Vekil değer (benzer bir büyüklükten alınmış), Varsayım (kaynakta bulunamamış, sonuca etkisi taranmış) ve "
      "Bu çalışma (yöntemin kendi tasarım seçimi). Tabloda "
      + ", ".join(f"{v} {k.lower() if k != 'Bu çalışma' else '“bu çalışma”'}" for k, v in tur_say.items())
      + " satırı bulunmaktadır.", "",
      "@TABLO Tablo E1. Simülasyon parametreleri, kullanılan değerler ve kaynakları",
      "@ORAN 2.3,2.4,3.3,1.2",
      "Parametre | Değer (taranan değerler) | Kaynak ve yeri | Tür"]
md += [" | ".join(r) for r in satirlar]
md += ["@TABLOSON", ""]
cikti = SONUC_KLASORU / "Ek1_parametre_tablosu.md"
cikti.write_text("\n".join(md), encoding="utf-8")
print(f"{len([r for r in satirlar if r[3]])} parametre satırı yazıldı: {cikti}")
print("Türlere göre:", tur_say)
