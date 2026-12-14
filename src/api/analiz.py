"""Bir mesajı baştan sona analiz eder: metin modeli + dolandırıcılık türü + link analizi -> sade Türkçe açıklama.

API (src/api/main.py) ve Telegram botu (src/bot/telegram_bot.py) bu tek fonksiyonu kullanır:

    from analiz import analiz_et
    sonuc = analiz_et("Kargonuz teslim edilemedi, adresinizi güncelleyin: ptt-teslimat.xyz")
    sonuc["karar"]      # "tehlikeli" | "şüpheli" | "güvenli"
    sonuc["aciklama"]   # {"baslik", "ozet", "sebepler", "oneriler"}

Açıklama şablonlarla üretilir (dış servis, API anahtarı ya da internet gerekmez; aynı mesaj hep aynı cevabı alır).
Kullanıcının mesajı hiçbir yere kaydedilmez ve loglanmaz (KVKK).
"""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
for klasor in ("model", "link", "veri"):
    sys.path.insert(0, str(KOK / "src" / klasor))

import metin_modeli  # noqa: E402
from link_analizi import link_analiz, linkleri_bul  # noqa: E402
from tur_kurallari import ACIKLAMA, tur_tahmin  # noqa: E402
from veri_seti import maskele  # noqa: E402

MAKS_UZUNLUK = 2000   # bir SMS/WhatsApp mesajı için fazlasıyla yeterli
MAKS_LINK = 5
YUKSEK_OLASILIK = 0.7  # bunun üstü (ya da yüksek riskli link) "tehlikeli"

TUR_ADI = {
    "kargo": "Sahte kargo", "banka": "Sahte banka", "resmi_kurum": "Sahte resmi kurum (icra, e-Devlet, HGS vb.)",
    "odul": "Sahte ödül / çekiliş", "yatirim_is": "Sahte yatırım / iş teklifi", "diger": "Diğer dolandırıcılık",
}

TUR_ONERISI = {
    "kargo": "Kargo firmaları adres güncellemek için linkle ücret istemez. Kargonuzu firmanın kendi "
             "uygulamasından ya da sitesine kendiniz girerek takip edin.",
    "banka": "Bankanız SMS ile şifre, kart bilgisi ya da onay kodu istemez. Bankanızı kartınızın arkasındaki "
             "numaradan kendiniz arayın.",
    "resmi_kurum": "İcra, dava ve ceza bildirimleri SMS'teki linkle görüntülenmez, linkle ödenmez. e-Devlet'e "
                   "tarayıcıya turkiye.gov.tr yazarak kendiniz girin.",
    "odul": "Katılmadığınız bir çekilişi kazanamazsınız. Ödülü almak için para, kart bilgisi ya da kod istenmesi "
            "dolandırıcılık işaretidir.",
    "yatirim_is": "Garantili ve kolay kazanç vaadi dolandırıcılık işaretidir. Tanımadığınız kişilere ya da "
                  "uygulamalara para yatırmayın.",
    "diger": "Tanıdığınız biri yeni bir numaradan para istiyorsa önce onu bildiğiniz eski numarasından arayıp "
             "teyit edin.",
}

GENEL_ONERILER = [
    "Mesajdaki linke tıklamayın.",
    "Kimseyle şifre, kart bilgisi ya da SMS ile gelen kodu paylaşmayın.",
    "Para göndermeyin; emin değilseniz bir yakınınıza danışın.",
]


def _isaretler(maskeli):
    """Maskelenmiş metindeki etiketlerden kullanıcıya anlamlı ek sebepler."""
    sebepler = []
    if "IBANX" in maskeli:
        sebepler.append("Mesajda bir IBAN var: sizden para göndermeniz isteniyor olabilir.")
    if "KODX" in maskeli or "KARTX" in maskeli:
        sebepler.append("Mesajda kod ya da kart numarası geçiyor: bunları kimseyle paylaşmayın.")
    return sebepler


def analiz_et(metin, usom=True):
    """Ham mesajı analiz eder. Sonuç JSON'a çevrilebilir bir sözlüktür."""
    metin = str(metin or "").strip()[:MAKS_UZUNLUK]
    if not metin:
        raise ValueError("Mesaj boş.")

    # 1) Metin modeli
    olasilik = metin_modeli.olasilik(metin)
    esik = metin_modeli.esik()
    model_uyarisi = olasilik is not None and olasilik >= esik

    # 2) Linkler (linklere girilmez; yalnızca adres yazısı ve USOM listesi)
    linkler = [dict(link_analiz(l, usom=usom), link=l) for l in linkleri_bul(metin)[:MAKS_LINK]]
    yuksek_link = [l for l in linkler if l["risk"] == "yüksek"]
    supheli_link = [l for l in linkler if l["risk"] == "şüpheli"]

    # 3) Karar
    if yuksek_link or (olasilik is not None and olasilik >= YUKSEK_OLASILIK):
        karar = "tehlikeli"
    elif model_uyarisi or supheli_link:
        karar = "şüpheli"
    else:
        karar = "güvenli"

    # 4) Tür ve açıklama
    tur, tur_kelimeleri = tur_tahmin(metin) if karar != "güvenli" else (None, [])
    sebepler, ipucu = [], []
    if model_uyarisi:
        ipucu = metin_modeli.isaret_eden_kelimeler(metin)
        cumle = "Mesajın dili dolandırıcılık mesajlarına benziyor"
        sebepler.append(cumle + (f" ({', '.join(ipucu)})." if ipucu else "."))
    for l in linkler:
        for s in l["sebepler"]:
            if l["risk"] != "düşük":
                sebepler.append(f"{l['alan_adi']}: {s}")
    if karar != "güvenli":
        sebepler.extend(_isaretler(maskele(metin)[0]))

    if karar == "güvenli":
        if olasilik is None:
            baslik = "Linklerde sorun bulunamadı"
            ozet = ("Metin modeli şu an çalışmadığı için yalnızca linkler kontrol edildi; mesajın kendisi hakkında "
                    "karar verilemedi. Tanımadığınız kişilere para göndermeyin, kod ve şifre paylaşmayın.")
        else:
            baslik = "Belirgin bir dolandırıcılık işareti bulunamadı"
            ozet = ("Bu mesajda bilinen dolandırıcılık kalıpları görülmedi. Yine de sistem her şeyi bilemez: "
                    "tanımadığınız kişilere para göndermeyin, kod ve şifre paylaşmayın.")
        oneriler = []
        for l in linkler:   # ör. "Resmi bir kurumun kendi adresi."
            if l["sebepler"]:
                sebepler.append(f"{l['alan_adi']}: {l['sebepler'][0]}")
    else:
        baslik = "Bu mesaj büyük ihtimalle dolandırıcılık" if karar == "tehlikeli" else "Bu mesaj şüpheli"
        ozet = f"Bu mesaj {ACIKLAMA[tur]} benziyor."
        ozet += " Linke tıklamayın." if linkler else " Para ya da bilgi göndermeyin."
        oneriler = [TUR_ONERISI[tur]] + [o for o in GENEL_ONERILER if linkler or "linke" not in o]

    return {
        "karar": karar,
        "tur": tur,
        "tur_adi": TUR_ADI.get(tur),
        "olasilik": None if olasilik is None else round(olasilik, 3),
        "esik": esik,
        "model_hazir": olasilik is not None,
        "linkler": [{k: l[k] for k in ("link", "alan_adi", "risk", "sebepler", "usom", "marka_taklidi", "model_skoru")}
                    for l in linkler],
        "ipuclari": ipucu,   # mesajda geçen, modelin dolandırıcılığa bağladığı kelimeler (arayüzde işaretlenir)
        "aciklama": {"baslik": baslik, "ozet": ozet, "sebepler": sebepler, "oneriler": oneriler,
                     "tur_ipuclari": tur_kelimeleri},
    }


def metin_olarak(sonuc):
    """Sonucu düz metne çevirir (Telegram botu ve komut satırı için)."""
    isaret = {"tehlikeli": "🔴", "şüpheli": "🟠", "güvenli": "🟢"}[sonuc["karar"]]
    a = sonuc["aciklama"]
    satirlar = [f"{isaret} {a['baslik']}", "", a["ozet"]]
    if a["sebepler"]:
        satirlar += ["", "Neden?"] + [f"• {s}" for s in a["sebepler"]]
    if a["oneriler"]:
        satirlar += ["", "Ne yapmalısınız?"] + [f"• {o}" for o in a["oneriler"]]
    if not sonuc["model_hazir"]:
        satirlar += ["", "(Not: Metin modeli yüklenmedi, yalnızca link ve kural kontrolü yapıldı.)"]
    return "\n".join(satirlar)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    mesaj = " ".join(sys.argv[1:]) or "Kargonuz teslim edilemedi. Adresinizi guncelleyin: ptt-teslimat-adres.xyz"
    print(metin_olarak(analiz_et(mesaj)))
