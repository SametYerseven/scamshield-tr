"""Mesajdaki linkleri analiz eder. Linklere hiç girilmez; yalnızca adresin yazısına ve listelere bakılır.

Kontroller:
1. USOM: Alan adı T.C. Siber Güvenlik Başkanlığı'nın zararlı adres listesinde mi?
2. Resmi adres: Bilinen bir kurumun/markanın resmi alan adı mı (ptt.gov.tr, turkiye.gov.tr ...)?
3. Marka taklidi: Alan adında bir marka geçiyor ama resmi adres değil mi (ptt-teslimat.xyz)?
4. Şüpheli özellikler: Link kısaltıcı, IP adresi, riskli uzantı, "giris-dogrula" gibi kelimeler.
5. XGBoost modeli: Adresin yazısından risk skoru (bkz. notebooks/05_link_modeli.ipynb).

Kullanım:
    from link_analizi import linkleri_bul, link_analiz
    for link in linkleri_bul(metin):
        sonuc = link_analiz(link)   # {"alan_adi", "risk", "sebepler", "usom", "model_skoru", ...}
"""
import json
import math
import re
import urllib.parse
import urllib.request
from collections import Counter
from functools import lru_cache
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
USOM_DOSYA = KOK / "data" / "link" / "usom.csv"
MODEL_DOSYA = KOK / "modeller" / "link_xgb.joblib"
USOM_API = "https://siberguvenlik.gov.tr/api/address/index"

# ---------------------------------------------------------------- linkleri bulma

TLD = ("com|net|org|info|biz|tr|io|co|me|ly|gl|cc|tv|us|uk|de|ru|cn|in|eu|fr|nl|ws|to|app|dev|xyz|top|club|online|site|"
       "store|shop|click|link|live|space|website|icu|cfd|sbs|buzz|lat|cloud|fun|vip|pro|life|world|today|best|mobi|"
       "page|work|rest|bond|monster|quest|homes|sa|su|pw|tk|ml|ga|cf|gq|im|ai|my|lol|win|bet|casino|news|help|support|"
       "services|digital|network|email|one|asia|host|tech|art|plus|run|mom|beauty|hair|skin|autos|boats|yachts|cyou")
LINK = re.compile(
    r"(?:https?://|www\.)[^\s<>\"']+"
    rf"|\b(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:{TLD})\b(?:/[^\s<>\"']*)?",
    re.IGNORECASE,
)


def linkleri_bul(metin):
    """Metindeki linkleri sırasıyla döndürür (tekrarsız)."""
    gorulen, sonuc = set(), []
    for m in LINK.finditer(str(metin)):
        link = m.group().rstrip(".,;:!?)]}'’\"")
        if link.lower() not in gorulen:
            gorulen.add(link.lower())
            sonuc.append(link)
    return sonuc


def alan_adi(link):
    """Linkten alan adını çıkarır: 'https://www.PTT-kargo.xyz/a?b' -> 'ptt-kargo.xyz'."""
    link = str(link).strip().replace("[.]", ".")
    if "://" not in link:
        link = "http://" + link
    host = (urllib.parse.urlsplit(link).hostname or "").lower().strip(".")
    try:
        host = host.encode("ascii").decode("idna") if "xn--" in host else host
    except UnicodeError:
        pass
    return re.sub(r"^(www\d?|m)\.", "", host)


IKI_SEVIYE = {"com.tr", "net.tr", "org.tr", "gov.tr", "edu.tr", "bel.tr", "k12.tr", "gen.tr", "biz.tr", "info.tr",
              "web.tr", "av.tr", "dr.tr", "pol.tr", "tsk.tr", "bbs.tr", "tel.tr", "name.tr", "co.uk", "org.uk",
              "com.au", "co.jp", "com.br", "co.in", "com.cn"}
KISITLI_TR = ("gov.tr", "edu.tr", "bel.tr", "k12.tr", "pol.tr", "tsk.tr", "av.tr", "dr.tr")  # belgeyle alınır


def kayitli_alan(host):
    """Kayıtlı alan adı: 'kampanya.turkcell.com.tr' -> 'turkcell.com.tr'."""
    p = host.split(".")
    n = 3 if ".".join(p[-2:]) in IKI_SEVIYE and len(p) >= 3 else 2
    return ".".join(p[-n:])


# ---------------------------------------------------------------- resmi adresler ve marka taklidi

# marka anahtarı -> resmi kayıtlı alan adları. Anahtar alan adının içinde aranır.
RESMI = {
    "ptt": ["ptt.gov.tr", "pttavm.com", "pttbank.com.tr"],
    "edevlet": ["turkiye.gov.tr"], "e-devlet": ["turkiye.gov.tr"],
    "hgs": ["ptt.gov.tr", "hgs.com.tr"], "ogs": ["kgm.gov.tr"],
    "sgk": ["sgk.gov.tr"], "gib": ["gib.gov.tr"], "uyap": ["uyap.gov.tr"], "egm": ["egm.gov.tr"],
    "mhrs": ["mhrs.gov.tr"], "enabiz": ["enabiz.gov.tr"], "belediye": [],  # belediyeler bel.tr kullanır
    "yurtici": ["yurticikargo.com"], "araskargo": ["araskargo.com.tr"], "mngkargo": ["mngkargo.com.tr"],
    "suratkargo": ["suratkargo.com.tr"], "hepsijet": ["hepsijet.com"],
    "trendyol": ["trendyol.com"], "hepsiburada": ["hepsiburada.com"], "n11": ["n11.com"],
    "sahibinden": ["sahibinden.com"], "letgo": ["letgo.com"], "dolap": ["dolap.com"], "amazon": ["amazon.com.tr", "amazon.com"],
    "garanti": ["garantibbva.com.tr", "garanti.com.tr"], "akbank": ["akbank.com"], "isbank": ["isbank.com.tr"],
    "ziraat": ["ziraatbank.com.tr", "ziraat.com.tr"], "yapikredi": ["yapikredi.com.tr"], "halkbank": ["halkbank.com.tr", "halkbank.com"],
    "vakifbank": ["vakifbank.com.tr"], "qnb": ["qnb.com.tr"], "denizbank": ["denizbank.com"], "enpara": ["enpara.com"],
    "teb": ["teb.com.tr"], "ing": ["ing.com.tr"], "kuveytturk": ["kuveytturk.com.tr"], "papara": ["papara.com"],
    "ininal": ["ininal.com"], "turkcell": ["turkcell.com.tr"], "vodafone": ["vodafone.com.tr"],
    "turktelekom": ["turktelekom.com.tr"], "netflix": ["netflix.com"], "instagram": ["instagram.com"],
    "whatsapp": ["whatsapp.com"], "facebook": ["facebook.com"], "apple": ["apple.com", "apple.co"], "icloud": ["icloud.com"],
    "paypal": ["paypal.com"], "getir": ["getir.com"], "yemeksepeti": ["yemeksepeti.com"],
    "amazonaws": ["amazonaws.com"],
}
# Başka kelimelerin içinde de geçenler ("teb" -> "tebrikler", "ogs" -> "blogs", "garanti" -> "garantili")
# yalnızca ayrı parça olarak aranır.
TAM_PARCA = {"ing", "teb", "gib", "egm", "ogs", "qnb", "garanti", "apple", "dolap", "getir", "amazon"}
MARKA_ADI = {"ptt": "PTT", "edevlet": "e-Devlet", "e-devlet": "e-Devlet",
             "hgs": "HGS", "ogs": "OGS", "sgk": "SGK", "gib": "Gelir İdaresi", "uyap": "UYAP", "egm": "Emniyet",
             "belediye": "belediye"}

# Türkiye'de lisanslı bahis siteleri; bunların dışındaki bahis/casino siteleri yasa dışıdır.
LISANSLI_BAHIS = {"iddaa.com", "misli.com", "nesine.com", "bilyoner.com", "oley.com", "tuttur.com", "birebin.com",
                  "sporttoto.gov.tr", "tjk.org", "hipodrom.com", "milliyetpiyango.gov.tr", "millipiyangoonline.com"}
BAHIS = re.compile(r"bahis|casino|kumar|slot|bet\d|\dbet|betting|betist|[a-z]{2,}bet$")
BAHIS_DEGIL = {"alphabet", "tibet", "sorbet", "barbet", "slotted", "sunpointgumbet"}  # gumbet: Bodrum

KISALTICI = {"bit.ly", "tinyurl.com", "t.ly", "cutt.ly", "is.gd", "rebrand.ly", "shorturl.at", "t.co", "goo.gl",
             "ow.ly", "s.id", "rb.gy", "tiny.cc", "bit.do", "shorte.st", "v.gd", "qr.ae", "bl.ink", "short.gy", "urlz.fr"}
RISKLI_TLD = {"xyz", "top", "click", "online", "site", "sbs", "space", "icu", "cfd", "buzz", "lat", "live", "shop",
              "store", "link", "fun", "vip", "rest", "bond", "monster", "quest", "cyou", "tk", "ml", "ga", "cf", "gq",
              "pw", "su", "cloud", "website", "win", "lol", "mom", "homes", "autos", "beauty", "hair", "skin"}
KELIMELER = ["giris", "login", "dogrula", "verify", "guncel", "update", "onay", "destek", "support", "basvuru", "iade",
             "odeme", "payment", "kampanya", "firsat", "hediye", "bonus", "cekilis", "takip", "teslim", "aidat", "kredi",
             "promosyon", "sikayet", "ceza", "borc", "secure", "guvenli", "account", "hesap", "musteri", "islem",
             "bilgi", "sorgula", "gov", "devlet", "resmi", "online", "mobil", "sube", "kart", "puan"]


def _parcalar(host):
    return [p for p in re.split(r"[.\-_]", host) if p]


def resmi_mi(host):
    k = kayitli_alan(host)
    resmiler = {r for liste in RESMI.values() for r in liste}
    return k in resmiler or host.endswith(KISITLI_TR)


def markalar(host):
    """Alan adında geçen marka anahtarları."""
    duz = host.replace("-", "").replace(".", "")
    parca = set(_parcalar(host))
    return [k for k in RESMI if (k in parca if k in TAM_PARCA else k.replace("-", "") in duz)]


def marka_taklidi(host):
    """Marka geçiyor ama alan adı resmi değilse markanın adını döndürür."""
    if resmi_mi(host):
        return None
    for k in markalar(host):
        if k != "amazonaws":
            return MARKA_ADI.get(k, k.capitalize())
    if re.search(r"(^|[.\-])gov([.\-]|tr|$)|govtr|gov-tr", host) and not host.endswith(".gov.tr"):
        return "devlet kurumu (gov.tr)"
    return None


# ---------------------------------------------------------------- model özellikleri


def _entropi(s):
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values()) if n else 0.0


def bahis_sitesi(host):
    """Yasa dışı bahis/casino sitesine benziyor mu? (Türkiye'de lisanslı siteler hariç)"""
    k = kayitli_alan(host)
    isim = k.split(".")[0]
    return k not in LISANSLI_BAHIS and isim not in BAHIS_DEGIL and bool(BAHIS.search(isim))


def ozellikler(host):
    """XGBoost modelinin kullandığı sayısal özellikler.

    Yalnızca **kayıtlı alan adına** bakılır ('kampanya.turkcell.com.tr' -> 'turkcell.com.tr'). Eğitimdeki güvenli siteler
    (Tranco) alt alan adı içermediği için alt alan adları modele verilirse model "alt alan adı varsa zararlı" diye öğrenir
    ve gerçek reklam linklerine (shop.adidas.com.tr) alarm verir. Alt alan adındaki marka taklidini kurallar yakalar.
    """
    host = kayitli_alan(alan_adi(host))
    kayit = host
    tld = host.rsplit(".", 1)[-1]
    isim = kayit.split(".")[0]
    harf = re.sub(r"[^a-z]", "", host)
    return {
        "uzunluk": len(host),
        "isim_uzunlugu": len(isim),
        "nokta": host.count("."),
        "tire": host.count("-"),
        "rakam": sum(c.isdigit() for c in host),
        "rakam_orani": sum(c.isdigit() for c in host) / max(len(host), 1),
        "sesli_orani": sum(c in "aeiou" for c in harf) / max(len(harf), 1),
        "entropi": _entropi(host),
        "en_uzun_parca": max((len(p) for p in _parcalar(host)), default=0),
        "parca_sayisi": len(_parcalar(host)),
        "cift_harf": len(re.findall(r"([a-z])\1", host)),
        "kelime_sayisi": sum(k in host for k in KELIMELER),
        "marka_var": int(bool(markalar(host))),
        "marka_taklidi": int(marka_taklidi(host) is not None),
        "tr_ortada": int("-tr" in isim or isim.endswith("tr")),
        "riskli_tld": int(tld in RISKLI_TLD),
        "tr_tld": int(tld == "tr"),
        "com_tld": int(tld == "com"),
        "kisitli_tr": int(host.endswith(KISITLI_TR)),
        "ip": int(bool(re.fullmatch(r"[\d.]+", host))),
        "punycode": int("xn--" in host),
        "yil": int(bool(re.search(r"20[12]\d", host))),
    }


# ---------------------------------------------------------------- USOM


@lru_cache(maxsize=1)
def _usom_kume():
    """data/link/usom.csv varsa yerel liste (hızlı, internetsiz); yoksa boş küme."""
    if not USOM_DOSYA.exists():
        return frozenset()
    import csv
    with open(USOM_DOSYA, encoding="utf-8") as f:
        return frozenset(r["url"].lower().strip() for r in csv.DictReader(f))


@lru_cache(maxsize=2048)
def _usom_api(host):
    """Yerel liste yoksa USOM API'sine sorar. Erişilemezse None (bilinmiyor) döner."""
    try:
        url = f"{USOM_API}?q={urllib.parse.quote(host)}&per-page=50"
        req = urllib.request.Request(url, headers={"User-Agent": "ScamShield-TR"})
        with urllib.request.urlopen(req, timeout=5) as y:
            kayitlar = json.loads(y.read())["models"]
        return any(k["url"].lower() == host for k in kayitlar)
    except Exception:
        return None


def usom_kontrol(host):
    """True: listede, False: listede değil, None: kontrol edilemedi. Üst alan adına da bakar."""
    adaylar = {host, kayitli_alan(host)}
    kume = _usom_kume()
    if kume:
        return any(a in kume for a in adaylar)
    sonuclar = [_usom_api(a) for a in adaylar]
    return True if any(sonuclar) else (None if None in sonuclar else False)


# ---------------------------------------------------------------- model ve birleşik analiz


@lru_cache(maxsize=1)
def _model():
    if not MODEL_DOSYA.exists():
        return None
    import joblib
    return joblib.load(MODEL_DOSYA)


def model_skoru(host):
    m = _model()
    if m is None:
        return None
    import pandas as pd
    return float(m["model"].predict_proba(pd.DataFrame([ozellikler(host)])[m["sutunlar"]])[0, 1])


def link_analiz(link, usom=True):
    """Tek bir link için risk düzeyi ('yüksek', 'şüpheli', 'düşük') ve Türkçe sebepler."""
    host = alan_adi(link)
    sonuc = {"link": link, "alan_adi": host, "usom": None, "marka_taklidi": None, "bahis": False, "model_skoru": None,
             "risk": "düşük", "sebepler": []}
    if not host:
        return sonuc
    sebep = sonuc["sebepler"]
    tld = host.rsplit(".", 1)[-1]

    if usom:
        sonuc["usom"] = usom_kontrol(host)
        if sonuc["usom"]:
            sebep.append("Bu adres USOM'un (Siber Güvenlik Başkanlığı) zararlı bağlantılar listesinde.")

    if resmi_mi(host) and not sonuc["usom"]:
        sebep.append("Resmi bir kurum veya bilinen bir markanın kendi adresi.")
        return sonuc

    if host in KISALTICI:
        sebep.append("Kısaltılmış link: gerçekte hangi siteye gittiği görünmüyor.")
    if host == "t.me" or host.endswith(".t.me"):
        sebep.append("Telegram'a yönlendiriyor.")
    sonuc["marka_taklidi"] = marka_taklidi(host)
    if sonuc["marka_taklidi"]:
        sebep.append(f"Adreste '{sonuc['marka_taklidi']}' geçiyor ama bu onun resmi adresi değil.")
    sonuc["bahis"] = bahis_sitesi(host)
    if sonuc["bahis"]:
        sebep.append("Yasa dışı bahis / casino sitesine benziyor.")
    alt = host[: -len(kayitli_alan(host))]
    if re.search(r"(com|gov|org)[.\-]tr[.\-]", alt):
        sebep.append("Adresin başı bir Türk sitesi gibi görünüyor ama asıl alan adı başka (" + kayitli_alan(host) + ").")
    if re.fullmatch(r"[\d.]+", host):
        sebep.append("Alan adı yerine IP adresi kullanılmış.")
    if tld in RISKLI_TLD:
        sebep.append(f"'.{tld}' uzantısı dolandırıcılık sitelerinde sık kullanılıyor.")

    sonuc["model_skoru"] = model_skoru(host)
    m = _model()
    s, esik = sonuc["model_skoru"], (m or {}).get("esik", 0.5)
    if s is not None and s >= esik:
        sebep.append(f"Adresin yazılışı dolandırıcılık sitelerine benziyor (model skoru {s:.2f}).")

    model_uyarisi = s is not None and s >= esik
    ek_isaret = tld in RISKLI_TLD or model_uyarisi or any(k in host for k in KELIMELER)
    if (sonuc["usom"] or sonuc["bahis"] or "Adresin başı" in " ".join(sebep)
            or (sonuc["marka_taklidi"] and ek_isaret) or (s is not None and s >= 0.98)):
        sonuc["risk"] = "yüksek"
    elif sebep:
        sonuc["risk"] = "şüpheli"
    return sonuc


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    ornek = sys.argv[1:] or ["ptt-teslimat-adres.xyz", "https://www.ptt.gov.tr/", "bit.ly/3abc", "trendyol.com/kampanya"]
    for link in ornek:
        print(link_analiz(link))
