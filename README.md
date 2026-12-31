# Hibrit RF/FSO Hat Karar Algoritması Simülasyonu

HAPS ile yer istasyonu arasındaki hibrit optik/RF hatta, kritik veriyi dinleme ve karıştırma saldırılarına karşı güvenli anlarda gönderen karar algoritmasının simülasyon yazılımıdır.

## Kurulum

Python 3.11 ya da daha yeni bir sürüm gerekir.

```
python -m pip install -r requirements.txt
```

## Çalıştırma

Bütün testler:

```
python calistir_hepsi.py
```

Kişisel bir bilgisayarda yaklaşık 3 saat sürer. Yalnızca son beş test şu komutla çalıştırılır ve yaklaşık 25 dakika sürer:

```
python calistir_hepsi.py S9 S10 S11 S12 S13
```

Sonuçlar `sonuclar` klasörüne kaydedilir ve oradaki dosyaların yerine geçer. S12'nin ölçtüğü süreler bilgisayara göre değişir.

Yalnızca doğrulama testi:

```
python calistir_hepsi.py T0
```

Testler sırayla çalıştırılmalıdır. Sistem düzeyi testleri (S2–S13), S1'in ürettiği tabloyu kullanır. S13, S10'un tablolarını da kullanır.

## Klasörler

- `config`: parametreler
- `src`: simülasyon modeli
- `deneyler`: testler ve istatistik hesapları
- `sonuclar`: raporda kullanılan sonuç dosyaları ve grafikler

## Son eklenen testler

- `S9_katman_katkisi.py`: her katmanın katkısı
- `S10_gecikme_payi.py`: 0,3 ms ölçüm gecikmesi ve güvenlik payı
- `S11_gizlilik_rakipleri.py`: hattı gizliliğe göre seçen yöntemlerle karşılaştırma ve dinleyici gücü
- `S12_karar_suresi.py`: karar süresi ve bellek
- `S13_kisa_bekleme.py`: kısa bekleme süreleri, planlayıcılı ve planlayıcısız

## Yapay zekâ kullanımı

Kodun yazılmasında ve sonuçların analizinde Claude (Anthropic) kullanılmıştır.

## Lisans

MIT Lisansı. Ayrıntılar `LICENSE` dosyasındadır.
