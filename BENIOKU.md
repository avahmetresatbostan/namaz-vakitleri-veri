# Namaz Vakitleri: vakit verisi

"Namaz Vakitleri" iPhone uygulaması için Diyanet İşleri Başkanlığı'nın resmî namaz vakitlerini
[Awqat Salah Rest API](https://awqatsalah.diyanet.gov.tr) üzerinden haftada bir çekip statik JSON olarak yayımlar.

- **Kaynak:** T.C. Diyanet İşleri Başkanlığı, Din İşleri Yüksek Kurulu. Vakitler değiştirilmeden yayımlanır.
- **Neden ayrı sunucu:** Awqat taahhüt formu gereği kullanıcı adı ve şifre üçüncü kişilerle paylaşılmaz; Kullanım
  Kılavuzu geliştiricilerin verileri mobil uygulamaları için kendi imkânlarıyla barındırmasını öngörür.
- **Gizli bilgiler:** yalnız GitHub'ın gizli değişkenlerinde (`AWQAT_EPOSTA`, `AWQAT_SIFRE`); depoda yoktur.
- **Çalışma:** `.github/workflows/vakitler.yml` (her pazartesi; elle de başlatılabilir). Çıktı `veri` dalındadır.
- **Kapsam:** `kapsam.json`.
