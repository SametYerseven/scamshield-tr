"""Ham mesajları maskeleyip data/mesajlar.csv veri setine ekler.

    python src/veri/veri_seti.py ekle     # ham mesajları maskele ve ekle
    python src/veri/veri_seti.py kontrol  # sayıları ve olası sorunları göster
    python src/veri/veri_seti.py bol      # data/egitim.csv ve data/test.csv oluştur

Ham mesajlar: data/ham/<kaynak>/<tur>.txt (kaynak: gercek, internet, sentetik)
Mesajlar, yalnızca --- yazan satırlarla ayrılır. # ile başlayan satırlar atlanır.

data/TurkishSMSCollection.csv varsa o da eklenir (kaynak: tsc). Normal mesajlar
normal, spam mesajlar reklam olur; dolandırıcılığa benzeyen spam'ler TSC_KURALLAR
ile ilgili türe alınır, ne olduğu belirsiz olanlar hiç eklenmez.
"""
import csv
import random
import re
import sys
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
HAM = KOK / "data" / "ham"
CIKTI = KOK / "data" / "mesajlar.csv"

DOLANDIRICILIK = ("kargo", "banka", "resmi_kurum", "odul", "yatirim_is", "diger")
TURLER = DOLANDIRICILIK + ("normal", "reklam")
KAYNAKLAR = ("gercek", "internet", "tsc", "sentetik")
TSC = KOK / "data" / "TurkishSMSCollection.csv"
SUTUNLAR = ["id", "metin", "dolandiricilik", "tur", "kaynak", "alan_adi"]

UZANTI = ("com|net|org|tr|ly|xyz|info|co|me|io|biz|online|site|top|club|shop|app|"
          "link|live|icu|cc|vip|pro|store|web|click|gl|gd|gg|to|ru|cn|page|dev|space|fun|website")
URL = re.compile(rf"(?:https?://|www\.)\S+|(?<![\w@.])(?:[\w-]+\.)+(?:{UZANTI})\b(?:[/?]\S*)?", re.I)
KODLU = re.compile(r"((?:kod|şifre|sifre|parola)\w*\s*:?\s*)\d{4,8}\b", re.I)

# Sıra önemli: uzun ve belirgin kalıplar önce maskelenir.
KURALLAR = [
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "EPOSTAX"),
    (re.compile(r"\bTR\s?\d{2}(?:\s?\d){22}\b", re.I), "IBANX"),
    (re.compile(r"(?<!\d)\d{4}(?:[ -]?\d{4}){3}(?!\d)"), "KARTX"),
    (re.compile(r"(?<!\d)(?:\+?90[ -]?)?\(?0?[2-58]\d{2}\)?[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)"), "TELEFONX"),
    (re.compile(r"(?<!\d)444[ -]?\d[ -]?\d{3}(?!\d)|(?<!\d)444[ -]?\d{2}[ -]?\d{2}(?!\d)"), "TELEFONX"),
    (re.compile(r"(?<!\d)0?8[05]0[ -]?\d{3}[ -]?\d[ -]?\d{3}(?!\d)"), "TELEFONX"),
    (re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)"), "TCKNX"),
    (re.compile(r"(?<!\d)(?:19|20)\d{2}\s?/\s?\d{2,7}(?!\d)"), "DOSYANOX"),
    (re.compile(r"\b\d{2} ?(?!TL)[A-Z]{1,3} ?\d{2,5}\b"), "PLAKAX"),
    (re.compile(r"\b(?=[A-Z0-9]*\d{6})[A-Z0-9]{9,}\b"), "NUMARAX"),
    (re.compile(r"(?<![\d.,])\d{7,}(?![\d.,])"), "NUMARAX"),
]

GENEL = "müvekkil|muvekkil|mükellef|mukellef|borçlu|borclu|alıcı|alici|müşteri|musteri|kullanıcı|kullanici|abone|vatandaş|vatandas|yetkili|üye|uye|veli|öğrenci|ogrenci"
HARF = "A-ZÇĞİÖŞÜa-zçğıöşü"
BUYUK = "A-ZÇĞİÖŞÜ"
ISIM = re.compile(
    rf"\b((?:[Ss]ayın|SAYIN|[Ss]ayin|SAYIN|[Mm]erhaba|[Ss]elam|[Dd]eğerli)\s+)"
    rf"(?!(?i:{GENEL}))((?:[{BUYUK}][{HARF}]+)(?:\s+[{BUYUK}][{HARF}]+){{0,2}})(?=\s*[,.!:])")


def maskele(metin):
    """(maskeli metin, mesajdaki alan adları) döndürür."""
    metin = re.sub(r"\s+", " ", metin).strip()
    for kalip, etiket in KURALLAR[:1]:      # e-postalar linkten önce
        metin = kalip.sub(etiket, metin)

    alanlar = []

    def link(m):
        adres = re.split(r"['’]", m.group())[0].rstrip(".,;:!?)")   # "site.com'da" -> "site.com"
        alan = re.sub(r"^https?://", "", adres, flags=re.I)
        alan = re.split(r"[/?#]", alan)[0].split("@")[-1].lower()
        alanlar.append(alan.replace(".", "[.]"))   # yanlışlıkla tıklanamasın
        return "LINKX" + m.group()[len(adres):]

    metin = URL.sub(link, metin)
    metin = KODLU.sub(r"\1KODX", metin)
    for kalip, etiket in KURALLAR[1:]:
        metin = kalip.sub(etiket, metin)
    metin = ISIM.sub(r"\1ISIMX", metin)
    return metin, " ".join(dict.fromkeys(alanlar))


def anahtar(metin):
    """Yalnızca noktalama, sayı veya büyük/küçük harfi farklı mesajlar tekrar sayılır."""
    m = metin.replace("I", "ı").replace("İ", "i").lower()
    m = m.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    return re.sub(r"[\W\d_]+", "", m)


# Turkish SMS Collection'daki spam'lerin çoğu gerçek firma reklamı. Bunlar reklam
# değil, dolandırıcılık ya da belirsiz (None = eklenmez). Sırayla denenir.
TSC_KURALLAR = [
    # Site adları sayı içerir (betkid3.com) ya da bilinen markalardır; "betashoes.com" gibi adlar uymamalı
    (r"bahis|bahs[iı]|casino|bet\w*\d+\.com|betist|jojobet|restbet|free ?bet|free ?spin|tl free", "diger"),
    (r"bayan [uü]yelerle", "diger"),
    (r"viagra|yemek tak[iı]m[iı]? kazand|cep telefonu kazand|evinizi .*kazand", "odul"),
    (r"(aidat|dosya ?masraf)\w*.*(iade|geri [oö]den)", "banka"),
    (r"icra ?f[iı]rsat|icradan yar[iı]|icral[iı]k ev|dava veya icra takibi var m[iı]", None),
]


def tsc_mesajlar():
    """(tur, metin) çiftleri; dosya yoksa boş."""
    if not TSC.exists():
        return
    with TSC.open(encoding="utf-8-sig", newline="") as f:
        for satir in csv.DictReader(f, delimiter=";"):
            metin, grup = (satir.get("Message") or "").strip(), (satir.get("Group") or "").strip()
            if not metin or grup not in ("1", "2"):
                continue
            if grup == "2":
                yield "normal", metin
                continue
            tur = "reklam"
            for kalip, hedef in TSC_KURALLAR:
                if re.search(kalip, metin, re.I):
                    tur = hedef
                    break
            if tur:
                yield tur, metin


def oku():
    if not CIKTI.exists():
        return []
    with CIKTI.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def ham_mesajlar(yol):
    metin = yol.read_text(encoding="utf-8-sig")
    satirlar = [s for s in metin.splitlines() if not s.startswith("#")]
    return [m.strip() for m in re.split(r"(?m)^\s*---\s*$", "\n".join(satirlar)) if m.strip()]


def ekle():
    kayitlar = oku()
    gorulen = {anahtar(k["metin"]): k["tur"] for k in kayitlar}
    sira = max((int(k["id"]) for k in kayitlar), default=0)
    eklenen = tekrar = 0

    def kaynaklar():
        for kaynak in KAYNAKLAR:
            if kaynak == "tsc":
                for tur, ham in tsc_mesajlar():
                    yield kaynak, tur, ham
                continue
            for yol in sorted((HAM / kaynak).glob("*.txt")):
                if yol.stem not in TURLER:
                    print(f"UYARI: {yol.name} atlandı, tür bilinmiyor")
                    continue
                for ham in ham_mesajlar(yol):
                    yield kaynak, yol.stem, ham

    for kaynak, tur, ham in kaynaklar():
        metin, alan = maskele(ham)
        a = anahtar(metin)
        if a in gorulen:
            tekrar += 1
            if gorulen[a] != tur:
                print(f"UYARI: aynı mesaj hem {gorulen[a]} hem {tur} olarak verilmiş: {metin[:50]}")
            continue
        gorulen[a] = tur
        sira += 1
        eklenen += 1
        kayitlar.append({"id": sira, "metin": metin, "dolandiricilik": int(tur in DOLANDIRICILIK),
                         "tur": tur, "kaynak": kaynak, "alan_adi": alan})
    yaz(CIKTI, kayitlar)
    print(f"Eklenen: {eklenen}, zaten var: {tekrar}, toplam: {len(kayitlar)}")


def yaz(yol, kayitlar):
    with yol.open("w", encoding="utf-8-sig", newline="") as f:
        y = csv.DictWriter(f, SUTUNLAR, delimiter=";")
        y.writeheader()
        y.writerows(kayitlar)


TEST_ORANI = 0.2
# TSC mesajlarının çoğu Türkçe karakter kullanılmadan yazılmış, sentetik mesajlarımızın çoğu
# ise Türkçe karakterli. Model "Türkçe karakter varsa dolandırıcılık" gibi bir kestirme
# öğrenmesin diye eğitimdeki sentetik mesajların bu oranı karaktersiz yazıma çevrilir.
KARAKTERSIZ_ORANI = 0.5
SADE = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def bol():
    """Sentetik mesajlar yalnızca eğitime girer. Test: tüm gerçek dolandırıcılık mesajları
    (gercek, internet, tsc) ve TSC'nin normal/reklam mesajlarından her türün %20'si."""
    kayitlar = oku()
    rastgele = random.Random(42)
    egitim, test = [], []
    tsc_olumsuz = {}
    for k in kayitlar:
        if k["kaynak"] == "sentetik":
            if rastgele.random() < KARAKTERSIZ_ORANI:
                k = {**k, "metin": k["metin"].translate(SADE)}
            egitim.append(k)
        elif k["kaynak"] == "tsc" and k["dolandiricilik"] == "0":
            tsc_olumsuz.setdefault(k["tur"], []).append(k)
        else:
            test.append(k)
    for tur, grup in tsc_olumsuz.items():
        rastgele.shuffle(grup)
        n = round(len(grup) * TEST_ORANI)
        test += grup[:n]
        egitim += grup[n:]
    egitim.sort(key=lambda k: int(k["id"]))
    test.sort(key=lambda k: int(k["id"]))
    yaz(KOK / "data" / "egitim.csv", egitim)
    yaz(KOK / "data" / "test.csv", test)
    for ad, d in (("Eğitim", egitim), ("Test", test)):
        dol = sum(k["dolandiricilik"] == "1" for k in d)
        print(f"{ad}: {len(d)} mesaj ({dol} dolandırıcılık, {len(d) - dol} değil)")


def kontrol():
    kayitlar = oku()
    sayim = Counter((k["tur"], k["kaynak"]) for k in kayitlar)
    print(f"{'Tür':<14}" + "".join(f"{k:>10}" for k in KAYNAKLAR))
    for t in TURLER:
        print(f"{t:<14}" + "".join(f"{sayim[t, k]:>10}" for k in KAYNAKLAR))
    print(f"{'TOPLAM':<14}" + "".join(f"{sum(r['kaynak'] == k for r in kayitlar):>10}" for k in KAYNAKLAR))

    sorunlar = []
    for k in kayitlar:
        if k["tur"] not in TURLER or k["kaynak"] not in KAYNAKLAR:
            sorunlar.append((k["id"], "tür veya kaynak hatalı"))
        elif k["dolandiricilik"] != str(int(k["tur"] in DOLANDIRICILIK)):
            sorunlar.append((k["id"], "dolandiricilik sütunu türle uyuşmuyor"))
        # Kişisel veri riski yalnızca toplanan gerçek mesajlarda var (TSC'de firma numaraları çok)
        if k["kaynak"] in ("gercek", "internet") and re.search(r"\d(?:[ -]?\d){6,}", k["metin"]):
            sorunlar.append((k["id"], "maskelenmemiş uzun numara olabilir"))
    for no, neden in sorunlar:
        print(f"KONTROL ET: id {no}: {neden}")
    print("Otomatik kontrolde sorun yok." if not sorunlar else f"{len(sorunlar)} satıra bakılmalı.")
    print("İsim ve adresler otomatik olarak tam yakalanamaz; gerçek mesajları gözle de kontrol et.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    komutlar = {"ekle": ekle, "kontrol": kontrol, "bol": bol}
    if len(sys.argv) != 2 or sys.argv[1] not in komutlar:
        sys.exit(__doc__)
    komutlar[sys.argv[1]]()
