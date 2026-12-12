"""Dolandırıcılık mesajının türünü anahtar kelimelerle tahmin eder.

Model yalnızca "dolandırıcılık mı?" sorusunu cevaplar. Tür için yeterli gerçek veri
olmadığından, mesajda geçen kelimelere bakan basit kurallar kullanılır. Kurallar
okunabilir olduğu için kullanıcıya "neden bu türe benziyor" diye de açıklanabilir.
"""
import re

TR_SADE = str.maketrans("çğıöşüâîû", "cgiosuaiu")

# Her tür için kelime kökleri. Türkçe karakterler sadeleştirilmiş, küçük harfle yazılır.
KURALLAR = {
    "resmi_kurum": [r"icra", r"haciz", r"\bdava", r"mahkeme", r"savci", r"e-?devlet", r"tebligat", r"hgs", r"ogs",
                    r"vergi", r"sgk", r"ceza", r"uyap", r"sorusturma", r"uzlas", r"muvekkil", r"hukuk", r"ifade",
                    r"trafik", r"otoyol", r"kopru", r"noter", r"nufus", r"polis", r"emniyet", r"bakanlig",
                    r"belediye", r"gib\b", r"emekli", r"avukat", r"yakalama", r"durusma"],
    "kargo": [r"kargo", r"gonderi(?!r)", r"teslim", r"kurye", r"paket", r"ptt", r"gumruk", r"adres"],
    "yatirim_is": [r"yatirim", r"kazanc", r"borsa", r"kripto", r"bitcoin", r"forex", r"hisse", r"gorev",
                   r"is ilan", r"evden", r"gunluk", r"getiri", r"kar payi", r"telegram", r"usdt", r"coin",
                   r"trader", r"komisyon", r"insan kaynak", r"\bcv", r"mulakat", r"depozito", r"is teklif",
                   r"part-?time", r"haftalik", r"pasif gelir"],
    "odul": [r"kazandin", r"tebrik", r"cekilis", r"hediye", r"odul", r"ikramiye", r"bedava", r"ucretsiz",
             r"sansli", r"anket", r"cark", r"kupon"],
    "diger": [r"anne", r"baba", r"abla", r"\babi\b", r"kardes", r"arkadas", r"yeni numara", r"telefonum",
              r"bahis", r"casino", r"freespin", r"slot", r"kumar", r"kod\w* (gonder|ilet|at|paylas)",
              r"whatsapp", r"instagram", r"telegram hesab", r"kapora", r"ilan", r"sahibinden", r"letgo", r"dolap",
              r"netflix", r"spotify", r"apple", r"icloud", r"bagis", r"yardim", r"ameliyat", r"kaza\b", r"bilet"],
    "banka": [r"banka", r"kart", r"aidat", r"kredi", r"sifre", r"bloke", r"eft\b", r"havale", r"iban",
              r"mobil bankacilik", r"internet sube", r"puan", r"limit", r"askiya", r"donduru", r"hesabiniz"],
}

# Kullanıcıya gösterilecek cümlenin parçası: "Bu mesaj <...> benziyor."
ACIKLAMA = {
    "kargo": "sahte kargo dolandırıcılığına",
    "banka": "sahte banka dolandırıcılığına",
    "resmi_kurum": "sahte resmi kurum (icra, e-Devlet, HGS vb.) dolandırıcılığına",
    "odul": "sahte ödül / çekiliş dolandırıcılığına",
    "yatirim_is": "sahte yatırım / iş teklifi dolandırıcılığına",
    "diger": "bir dolandırıcılık mesajına",
}


def sadelestir(metin):
    return str(metin).replace("I", "ı").replace("İ", "i").lower().translate(TR_SADE)


def tur_tahmin(metin):
    """(tür, eşleşen kelimeler) döndürür. Hiçbir kural tutmazsa tür "diger" olur."""
    m = sadelestir(metin)
    puanlar = {}
    for tur, kaliplar in KURALLAR.items():
        eslesen = [k for k in kaliplar if re.search(k, m)]
        if eslesen:
            puanlar[tur] = eslesen
    if not puanlar:
        return "diger", []
    # En çok kelimesi eşleşen tür kazanır. Eşitlikte KURALLAR'da önce gelen kazanır; bu yüzden
    # daha belirgin türler önde, "kart", "hesap" gibi genel kelimeleri olan banka sonda.
    tur = max(puanlar, key=lambda t: len(puanlar[t]))
    return tur, puanlar[tur]
