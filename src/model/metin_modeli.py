"""Dolandırıcılık metin modeli: eğitim ve tahmin.

notebooks/03_dolandiricilik_modeli.ipynb'deki modelin aynısı (TF-IDF kelime + karakter n-gram,
Lojistik Regresyon, eşik 0,3), notebook açmadan eğitilip API'de kullanılabilsin diye betik halinde.

    python src/model/metin_modeli.py egit              # data/egitim.csv -> modeller/dolandiricilik_lr.joblib
    python src/model/metin_modeli.py dene "mesaj..."   # tek mesajı dene

Tahminden önce mesaj, veri setindekiyle aynı şekilde maskelenir (src/veri/veri_seti.py maskele):
eğitimde model "IBANX", "KODX" gibi etiketler gördü, tahminde de aynılarını görmeli.
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "src" / "veri"))
from veri_seti import maskele  # noqa: E402

MODEL_DOSYA = KOK / "modeller" / "dolandiricilik_lr.joblib"
EGITIM = KOK / "data" / "egitim.csv"
TEST = KOK / "data" / "test.csv"
ESIK = 0.3  # 03 notebook'ta seçilen eşik (raporda: ilk test sonuçları görüldükten sonra seçildi)
RANDOM_STATE = 42

# ---------------------------------------------------------------- ön işleme (03 notebook ile birebir aynı)

TR_SADE = str.maketrans("çğıöşüâîû", "cgiosuaiu")
URL = re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+(\.[\w-]+)*\.(com|net|org|tr|ly|xyz|info|co|me|io|biz|online|site|top|club)\b(/\S*)?)")
TEL = re.compile(r"(\+?90\s?|0)?5\d{2}\s?\d{3}\s?\d{2}\s?\d{2}")
PARA = re.compile(r"\d+([.,]\d+)*\s?(tl|lira|try|₺)(?!\w)")
SAYI = re.compile(r"\d+")


def temizle(metin):
    m = str(metin).replace("I", "ı").replace("İ", "i").lower().translate(TR_SADE)
    m = URL.sub(" linkx ", m)
    m = TEL.sub(" telefonx ", m)
    m = PARA.sub(" parax ", m)
    m = SAYI.sub(" sayix ", m)
    return re.sub(r"\s+", " ", m).strip()


def hazirla(ham_metin):
    """Kullanıcının yapıştırdığı ham mesaj -> modelin gördüğü metin."""
    return temizle(maskele(str(ham_metin))[0])


# ---------------------------------------------------------------- eğitim


def yeni_model():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline

    ozellik = FeatureUnion([
        ("kelime", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("karakter", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)),
    ])
    return Pipeline([("ozellik", ozellik),
                     ("model", LogisticRegression(max_iter=3000, C=10, class_weight="balanced"))])


def _oku(yol):
    import pandas as pd
    return pd.read_csv(yol, sep=";", encoding="utf-8-sig", keep_default_na=False)


def egit():
    """data/egitim.csv ile eğitir, data/test.csv varsa ölçer, modeli kaydeder."""
    import joblib

    if not EGITIM.exists():
        sys.exit(f"{EGITIM} yok. Önce: python src/veri/veri_seti.py ekle && python src/veri/veri_seti.py bol")
    egitim = _oku(EGITIM)
    # Veri seti zaten maskeli; burada yalnızca temizle uygulanır (notebook ile aynı).
    model = yeni_model().fit(egitim["metin"].apply(temizle), egitim["dolandiricilik"].astype(int).values)
    print(f"Eğitim: {len(egitim)} mesaj, {int(egitim['dolandiricilik'].astype(int).sum())} dolandırıcılık")

    if TEST.exists():
        from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
        test = _oku(TEST)
        y = test["dolandiricilik"].astype(int).values
        p = model.predict_proba(test["metin"].apply(temizle))[:, 1]
        t = (p >= ESIK).astype(int)
        print(f"Test ({len(test)} mesaj, eşik {ESIK}): precision {precision_score(y, t):.3f}  "
              f"recall {recall_score(y, t):.3f}  F1 {f1_score(y, t):.3f}  AUC {roc_auc_score(y, p):.3f}")

    MODEL_DOSYA.parent.mkdir(exist_ok=True)
    joblib.dump({"model": model, "esik": ESIK, "temizle_kaynak": "src/model/metin_modeli.py"}, MODEL_DOSYA)
    print("Kaydedildi:", MODEL_DOSYA)
    _yukle.cache_clear()


# ---------------------------------------------------------------- tahmin


@lru_cache(maxsize=1)
def _yukle():
    if not MODEL_DOSYA.exists():
        return None
    import joblib
    return joblib.load(MODEL_DOSYA)


def model_hazir():
    return _yukle() is not None


def esik():
    paket = _yukle()
    return (paket or {}).get("esik", ESIK)


def olasilik(ham_metin):
    """Dolandırıcılık olasılığı (0-1). Model dosyası yoksa None."""
    paket = _yukle()
    if paket is None:
        return None
    return float(paket["model"].predict_proba([hazirla(ham_metin)])[0, 1])


def isaret_eden_kelimeler(ham_metin, n=5):
    """Mesajda geçen ve modelin dolandırıcılığa en çok bağladığı kelimeler (açıklama için)."""
    paket = _yukle()
    if paket is None:
        return []
    model = paket["model"]
    ozellik, lr = model.named_steps["ozellik"], model.named_steps["model"]
    kelime_vec = dict(ozellik.transformer_list)["kelime"]
    sozluk = kelime_vec.vocabulary_
    agirlik = lr.coef_[0]
    # FeatureUnion'da kelime özellikleri önce gelir; indeksler kelime_vec ile aynı.
    metin = hazirla(ham_metin)
    analiz = kelime_vec.build_analyzer()
    adaylar = {t: agirlik[sozluk[t]] for t in set(analiz(metin)) if t in sozluk}
    secilen = []
    for t, w in sorted(adaylar.items(), key=lambda x: -x[1]):
        parcalar = t.split()
        # Maske etiketleri ("linkx") ve bağlaçlar kullanıcıya bir şey anlatmaz
        if w <= 0 or re.search(r"[a-z]+x\b", t) or all(p in DOLGU or len(p) < 3 for p in parcalar):
            continue
        # "teslim edilemedi" seçildiyse ayrıca "edilemedi"yi gösterme (ya da tersi)
        if any(set(parcalar) <= set(s.split()) or set(s.split()) <= set(parcalar) for s in secilen):
            continue
        secilen.append(t)
        if len(secilen) == n:
            break
    # Model Türkçe karaktersiz görür ("hesabiniz"); kullanıcıya mesajdaki yazılışıyla göster ("hesabınız").
    asil = {}
    for kelime in re.findall(r"\w+", str(ham_metin)):
        kucuk = kelime.replace("I", "ı").replace("İ", "i").lower()
        asil.setdefault(kucuk.translate(TR_SADE), kucuk)
    return [" ".join(asil.get(p, p) for p in t.split()) for t in secilen]


DOLGU = {"icin", "ile", "ve", "bir", "bu", "da", "de", "en", "mi", "ne", "size", "sizin", "olarak", "icinde", "veya",
         "lutfen", "tl"}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) >= 2 and sys.argv[1] == "egit":
        egit()
    elif len(sys.argv) >= 3 and sys.argv[1] == "dene":
        mesaj = " ".join(sys.argv[2:])
        p = olasilik(mesaj)
        if p is None:
            sys.exit("Model yok. Önce: python src/model/metin_modeli.py egit")
        print(f"Olasılık: {p:.3f}  (eşik {esik()})  ipuçları: {isaret_eden_kelimeler(mesaj)}")
    else:
        sys.exit(__doc__)
