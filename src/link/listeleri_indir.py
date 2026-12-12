"""Link modeli için listeleri indirir (proje kökünden çalıştırın).

    python src/link/listeleri_indir.py usom     # USOM zararlı alan adları  -> data/link/usom.csv
    python src/link/listeleri_indir.py tranco   # Tranco popüler siteler    -> data/link/tranco.csv

USOM: T.C. Siber Güvenlik Başkanlığı'nın otomatik erişim için yayımladığı API (https://siberguvenlik.gov.tr/api).
Tranco: Araştırmalar için hazırlanan en popüler 1 milyon site listesi (https://tranco-list.eu).
İki dosya da data/ altında kalır, repoya yüklenmez.
"""
import csv
import io
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
KLASOR = KOK / "data" / "link"
USOM_API = "https://siberguvenlik.gov.tr/api/address/index"
TRANCO = "https://tranco-list.eu/top-1m.csv.zip"
BASLIK = {"User-Agent": "ScamShield-TR (universite projesi)"}


def getir(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=BASLIK), timeout=120) as y:
        return y.read()


def usom():
    """Tüm alan adı kayıtlarını sayfa sayfa indirir (sayfa başına 9999 kayıt)."""
    KLASOR.mkdir(parents=True, exist_ok=True)
    hedef = KLASOR / "usom.csv"
    alanlar = ["url", "desc", "connectiontype", "source", "criticality_level", "date"]
    sayfa, toplam = 0, None
    with open(hedef, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        w.writeheader()
        while True:
            veri = json.loads(getir(f"{USOM_API}?type=domain&per-page=9999&page={sayfa}"))
            w.writerows(veri["models"])
            toplam = veri["pageCount"]
            print(f"\rUSOM sayfa {sayfa + 1}/{toplam}", end="", flush=True)
            sayfa += 1
            if sayfa >= toplam or not veri["models"]:
                break
            time.sleep(1)  # sunucuyu yormamak için
    print(f"\nKaydedildi: {hedef} ({veri['totalCount']} kayıt)")


def tranco():
    KLASOR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(getir(TRANCO))) as z:
        icerik = z.read(z.namelist()[0]).decode("utf-8")
    hedef = KLASOR / "tranco.csv"
    hedef.write_text("sira,alan_adi\n" + icerik, encoding="utf-8")
    print(f"Kaydedildi: {hedef} ({icerik.count(chr(10))} site)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    komutlar = {"usom": usom, "tranco": tranco}
    if len(sys.argv) != 2 or sys.argv[1] not in komutlar:
        sys.exit(__doc__)
    komutlar[sys.argv[1]]()
