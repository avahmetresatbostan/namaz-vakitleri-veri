# Namaz Vakitleri: vakit verisi

"Namaz Vakitleri" iPhone uygulaması için Diyanet İşleri Başkanlığı'nın resmî namaz vakitlerini
[Awqat Salah Rest API](https://awqatsalah.diyanet.gov.tr) üzerinden çekip statik JSON olarak yayımlar. Her gün yerlerin yedide biri yenilenir; her yer haftada bir güncellenir.

- **Kaynak:** T.C. Diyanet İşleri Başkanlığı, Din İşleri Yüksek Kurulu. Vakitler değiştirilmeden yayımlanır.
- **Neden ayrı sunucu:** Awqat taahhüt formu gereği kullanıcı adı ve şifre üçüncü kişilerle paylaşılmaz; Kullanım
  Kılavuzu geliştiricilerin verileri mobil uygulamaları için kendi imkânlarıyla barındırmasını öngörür.
- **Gizli bilgiler:** yalnız GitHub'ın gizli değişkenlerinde (`AWQAT_EPOSTA`, `AWQAT_SIFRE`); depoda yoktur.
- **Çalışma:** `.github/workflows/vakitler.yml` (her gün 04:17 TSİ; elle de başlatılabilir). Çıktı `veri` dalındadır.
- **Kapsam:** Diyanet listesindeki bütün yerler (8.608 ilçe); güvenlik sınırı `kapsam.json`.
- **Yayın:** GitHub Pages, `veri` dalı (`yerler/`, `vakitler/<ilçe>.json`, `durum.json`).
