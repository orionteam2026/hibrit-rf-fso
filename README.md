# Hibrit RF/FSO Hat Karar Algoritması Simülasyonu

Uydu–HAPS–yer haberleşmesinde hava durumu, karıştırma saldırısı ve veri önceliğine göre optik ya da RF hattını seçen karar algoritmasının simülasyon yazılımıdır.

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

Kişisel bir bilgisayarda yaklaşık 2–3 saat sürer. Sonuçlar `sonuclar` klasörüne kaydedilir.

Yalnızca doğrulama testi:

```
python calistir_hepsi.py T0
```

Testler sırayla çalıştırılmalıdır. Sistem düzeyi testleri (S2–S8), S1'in ürettiği tabloyu kullanır.

## Klasörler

- `config`: parametreler
- `src`: simülasyon modeli
- `deneyler`: testler ve istatistik hesapları
