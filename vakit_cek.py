#!/usr/bin/env python3
"""Diyanet Awqat Salah API'sinden namaz vakitlerini çekip statik JSON olarak yayımlar.

Neden: Awqat taahhüt formu gereği kullanıcı adı ve şifre üçüncü kişilerle paylaşılmaz, bu yüzden
uygulamaya konamaz. Kullanım Kılavuzu (5. İstek Kotası) geliştiricilerin verileri "mobil veya web
uygulamaları için kendi imkanları ile" barındırmasını öngörür. Bu betik GitHub Actions'ta çalışır;
şifre yalnızca GitHub'ın gizli değişkenlerindedir (AWQAT_EPOSTA, AWQAT_SIFRE), hiçbir yere yazılmaz.

Kipler:
  kesif  yer listeleri, kota ve birkaç örnek ilçenin aylık vakti (biçimi görmek için)
  tam    bütün yerlerin aylık vakitleri (ilk kurulum)
  dilim  yerlerin yedide biri (kimlik % 7 == haftanın günü); günlük çalışınca her yer haftada bir yenilenir

Çıktı (cikti/ klasörü, 'veri' dalına gönderilir ve GitHub Pages'ten yayımlanır):
  durum.json                      son çalışma özeti (sayılar, kota; gizli bilgi yok)
  yerler/ulkeler.json             [{id, ad, adEn}]
  yerler/iller/<ulkeId>.json      [{id, ad, adEn}]
  yerler/ilceler/<ilId>.json      [{id, ad, adEn, enlem, boylam}]
  vakitler/<ilceId>.json          {id, guncellendi, gunler: [{t, v[6], h, k}]}
"""
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

TABAN = "https://awqatsalah.diyanet.gov.tr"
CIKTI = "cikti"
ONCEKI = "onceki"          # önceki çalışmanın 'veri' dalı (varsa); güncellenmeyen dosyalar korunur
BEKLEME = 0.2              # istekler arası saniye (sisteme yük bindirmemek için)


class Istemci:
    def __init__(self, eposta, sifre):
        self._eposta, self._sifre = eposta, sifre
        self._token = None
        self._token_zamani = 0.0
        self.istek_sayisi = 0

    def _istek(self, yol, govde=None, yetkili=True):
        veri = json.dumps(govde).encode() if govde is not None else None
        r = urllib.request.Request(TABAN + yol, data=veri, method="POST" if veri else "GET")
        r.add_header("Accept", "application/json")
        r.add_header("User-Agent", "NamazVakitleri-veri/1.0 (iOS uygulamasi icin aylik onbellek)")
        if veri:
            r.add_header("Content-Type", "application/json")
        if yetkili:
            r.add_header("Authorization", "Bearer " + self._gecerli_token())
        self.istek_sayisi += 1
        time.sleep(BEKLEME)
        try:
            with urllib.request.urlopen(r, timeout=60) as y:
                return json.load(y)
        except urllib.error.HTTPError as e:
            # Gövde hata ayrıntısı içerebilir; token ya da şifre içermez.
            ayrinti = e.read()[:300].decode("utf-8", "replace")
            raise RuntimeError(f"{yol} -> HTTP {e.code}: {ayrinti}") from None

    def _gecerli_token(self):
        # Access token 45 dk geçerli; 40 dakikada bir yeniden giriş yapılır.
        if self._token is None or time.time() - self._token_zamani > 40 * 60:
            yanit = self._istek("/Auth/Login", {"email": self._eposta, "password": self._sifre}, yetkili=False)
            if not yanit.get("success") or not yanit.get("data"):
                raise RuntimeError("Giriş başarısız: " + str(yanit.get("message")))
            self._token = yanit["data"]["accessToken"]
            self._token_zamani = time.time()
        return self._token

    def al(self, yol):
        yanit = self._istek(yol)
        if not yanit.get("success", True):
            raise RuntimeError(f"{yol}: {yanit.get('message')}")
        return yanit.get("data")


def yaz(yol, veri):
    tam = os.path.join(CIKTI, yol)
    os.makedirs(os.path.dirname(tam), exist_ok=True)
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, separators=(",", ":"))


def yer(o):
    """Yer kaydını sade biçime çevirir (v1/v2 alan adları farklı olabilir)."""
    d = {"id": o.get("id"), "ad": o.get("name") or o.get("code"),
         "adEn": o.get("enName") or o.get("code") or o.get("normalizedName") or o.get("name")}
    if o.get("latitude") is not None:
        d["enlem"], d["boylam"] = o.get("latitude"), o.get("longitude")
    return d


def gunler(kayitlar):
    sonuc = []
    for g in kayitlar or []:
        sonuc.append({
            "t": g.get("gregorianDateShort"),
            "v": [g.get("fajr"), g.get("sunrise"), g.get("dhuhr"), g.get("asr"), g.get("maghrib"), g.get("isha")],
            "h": g.get("hijriDateLong"),
            "k": g.get("qiblaTime"),
        })
    return sonuc


def anahtarlar(liste):
    return sorted(liste[0].keys()) if isinstance(liste, list) and liste and isinstance(liste[0], dict) else None


def main():
    kip = (sys.argv[1] if len(sys.argv) > 1 else "kesif").strip()
    eposta, sifre = os.environ.get("AWQAT_EPOSTA", ""), os.environ.get("AWQAT_SIFRE", "")
    if not eposta or not sifre:
        sys.exit("AWQAT_EPOSTA ve AWQAT_SIFRE gizli değişkenleri tanımlı değil.")

    # Önceki yayını koru (bu çalışmada yenilenmeyen dosyalar silinmesin).
    shutil.rmtree(CIKTI, ignore_errors=True)
    if os.path.isdir(ONCEKI):
        shutil.copytree(ONCEKI, CIKTI, ignore=shutil.ignore_patterns(".git"))
    os.makedirs(CIKTI, exist_ok=True)

    api = Istemci(eposta, sifre)
    durum = {"kip": kip, "basladi": datetime.now(timezone.utc).isoformat(timespec="seconds"), "hatalar": []}

    ulkeler = api.al("/api/Place/Countries") or []
    iller = api.al("/api/v2/Place/States") or []
    ilceler = api.al("/api/v2/Place/Cities") or []
    durum["sayilar"] = {"ulke": len(ulkeler), "il": len(iller), "ilce": len(ilceler)}
    durum["alanlar"] = {"ulke": anahtarlar(ulkeler), "il": anahtarlar(iller), "ilce": anahtarlar(ilceler)}

    if kip == "kesif":
        durum["ornekler"] = {"ulke": ulkeler[:3], "il": iller[:3], "ilce": ilceler[:3]}
        durum["turkiye_adaylari"] = [u for u in ulkeler if "TÜRK" in str(u).upper() or "TURK" in str(u).upper()]
        ornekler = [s for s in os.environ.get("ORNEK_ILCELER", "9541,9206").split(",") if s.strip()]
        durum["ornek_vakitler"] = {}
        for i in ornekler:
            try:
                ham = api.al(f"/api/PrayerTime/Monthly/{i.strip()}")
                durum["ornek_vakitler"][i] = {"gun_sayisi": len(ham or []), "alanlar": anahtarlar(ham),
                                             "ilk_gun": (ham or [None])[0], "son_gun_tarihi": (ham or [{}])[-1].get("gregorianDateShort")}
            except Exception as e:  # noqa: BLE001
                durum["hatalar"].append(str(e))
        try:
            durum["kota"] = api.al("/api/Quota/My")
        except Exception as e:  # noqa: BLE001
            durum["hatalar"].append(str(e))
    else:
        with open("kapsam.json", encoding="utf-8") as f:
            kapsam = json.load(f)
        # Yer listeleri (uygulamadaki şehir seçimi için)
        yaz("yerler/ulkeler.json", [yer(u) for u in ulkeler])
        il_ulke = {}
        for ilce in ilceler:
            st, ul = ilce.get("state") or {}, ilce.get("country") or {}
            if st.get("id") is not None and ul.get("id") is not None:
                il_ulke[st["id"]] = ul["id"]
        for il in iller:
            ulke_id = (il.get("country") or {}).get("id") or il.get("countryId")
            if ulke_id is not None:
                il_ulke[il["id"]] = ulke_id
        ulke_iller, il_ilceler = {}, {}
        for il in iller:
            ulke_iller.setdefault(il_ulke.get(il["id"]), []).append(yer(il))
        for ilce in ilceler:
            il_id = (ilce.get("state") or {}).get("id") or ilce.get("stateId")
            il_ilceler.setdefault(il_id, []).append(yer(ilce))
        for ulke_id, liste in ulke_iller.items():
            if ulke_id is not None:
                yaz(f"yerler/iller/{ulke_id}.json", liste)
        for il_id, liste in il_ilceler.items():
            if il_id is not None:
                yaz(f"yerler/ilceler/{il_id}.json", liste)

        # Vakitler: bütün ilçeler (tam) ya da bugünün dilimi (dilim)
        hedef = sorted(ilce["id"] for ilce in ilceler)
        if kip == "dilim":
            gun = datetime.now(timezone.utc).weekday()
            hedef = [i for i in hedef if i % 7 == gun]
            durum["dilim"] = gun
        sinir = int(kapsam.get("calisma_basina_en_fazla", 10000))
        simdi = datetime.now(timezone.utc).isoformat(timespec="seconds")
        basarili = 0
        for ilce_id in hedef[:sinir]:
            try:
                ham = api.al(f"/api/PrayerTime/Monthly/{ilce_id}")
                yaz(f"vakitler/{ilce_id}.json", {"id": ilce_id, "guncellendi": simdi, "gunler": gunler(ham)})
                basarili += 1
            except Exception as e:  # noqa: BLE001
                durum["hatalar"].append(str(e))
                if len(durum["hatalar"]) > 50:
                    durum["hatalar"].append("Çok fazla hata; çalışma durduruldu.")
                    break
        durum["vakit"] = {"hedef": len(hedef), "basarili": basarili}
        try:
            durum["kota"] = api.al("/api/Quota/My")
        except Exception as e:  # noqa: BLE001
            durum["hatalar"].append(str(e))

    durum["istek_sayisi"] = api.istek_sayisi
    durum["bitti"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    yaz("durum.json", durum)
    open(os.path.join(CIKTI, ".nojekyll"), "w").close()
    print(json.dumps({k: durum.get(k) for k in ("kip", "sayilar", "vakit", "istek_sayisi")}, ensure_ascii=False))
    print("hata sayısı:", len(durum["hatalar"]))


if __name__ == "__main__":
    main()
