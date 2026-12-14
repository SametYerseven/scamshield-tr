"""ScamShield TR Telegram botu.

Kullanıcı şüpheli mesajı bota iletir (forward) ya da yapıştırır, bot sonucu sade Türkçe ile yazar.
Analiz, API ile aynı fonksiyonla (src/api/analiz.py) yapılır; ayrı sunucu gerekmez.

Kurulum:
1. Telegram'da @BotFather'a /newbot yazıp bot oluşturun, verdiği token'ı alın.
2. Token'ı ortam değişkeni olarak verin (token'ı koda ya da repoya YAZMAYIN):
       Windows PowerShell:  $env:TELEGRAM_TOKEN="123456:ABC..."
       Linux/macOS:         export TELEGRAM_TOKEN="123456:ABC..."
3. Proje kökünden çalıştırın:  python src/bot/telegram_bot.py

Mesajlar kaydedilmez ve loglanmaz (KVKK); yalnızca sayaç tutulur.
"""
import os
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
import analiz  # noqa: E402

API = "https://api.telegram.org/bot{token}/{metot}"

KARSILAMA = (
    "Merhaba! 🛡️ Ben ScamShield TR.\n\n"
    "Şüphelendiğiniz bir SMS ya da WhatsApp mesajını bana yapıştırın veya iletin, "
    "dolandırıcılık olup olmadığını kontrol edeyim.\n\n"
    "Mesajınız kaydedilmez. Linklere girmem; yalnızca adresin yazılışına ve USOM'un zararlı adres listesine bakarım."
)
YARDIM = (
    "Nasıl kullanılır?\n"
    "1. Şüpheli mesajı kopyalayın.\n"
    "2. Buraya yapıştırıp gönderin.\n"
    "3. Birkaç saniye içinde sonucu yazarım.\n\n"
    "🔴 Tehlikeli: büyük ihtimalle dolandırıcılık\n"
    "🟠 Şüpheli: dikkatli olun\n"
    "🟢 Güvenli görünüyor: belirgin bir işaret yok (yine de para göndermeden önce teyit edin)"
)


class Bot:
    def __init__(self, token):
        self.token = token
        self.oturum = requests.Session()

    def cagir(self, metot, **veri):
        y = self.oturum.post(API.format(token=self.token, metot=metot), json=veri, timeout=60)
        y.raise_for_status()
        return y.json()["result"]

    def gonder(self, sohbet, metin):
        self.cagir("sendMessage", chat_id=sohbet, text=metin, disable_web_page_preview=True)

    def isle(self, mesaj):
        sohbet = mesaj["chat"]["id"]
        metin = (mesaj.get("text") or mesaj.get("caption") or "").strip()
        if metin in ("/start", "/basla"):
            return self.gonder(sohbet, KARSILAMA)
        if metin in ("/help", "/yardim"):
            return self.gonder(sohbet, YARDIM)
        if not metin:
            return self.gonder(sohbet, "Lütfen mesajı yazı olarak gönderin (fotoğraf ya da ses okuyamıyorum).")
        self.cagir("sendChatAction", chat_id=sohbet, action="typing")
        sonuc = analiz.analiz_et(metin)
        self.gonder(sohbet, analiz.metin_olarak(sonuc))

    def calis(self):
        try:
            ben = self.cagir("getMe")
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code in (401, 404):
                sys.exit("Token geçersiz. .telegram_token dosyasını silip doğru token ile tekrar başlatın.")
            raise
        except requests.RequestException as e:
            sys.exit(f"Telegram'a bağlanılamadı ({type(e).__name__}). İnternet bağlantınızı kontrol edin.")
        # Sunucudaki webhook açıksa getUpdates çalışmaz; yerel deneme için kapatılır.
        # (Sunucu bir sonraki yeniden başlatmada webhook'u kendisi geri kurar.)
        if self.cagir("getWebhookInfo").get("url"):
            print("Uyarı: Bot sunucuda (webhook) çalışıyordu; yerel deneme için webhook kapatıldı.")
            print("        Sunucudaki botu geri açmak için Render'da servisi yeniden başlatın (Manual Deploy / Restart).")
            self.cagir("deleteWebhook")
        print(f"Bot çalışıyor: @{ben['username']}  (durdurmak için Ctrl+C)")
        print(f"Telegram'da https://t.me/{ben['username']} adresini açıp /start yazın.")
        sira, sayac = None, 0
        while True:
            try:
                guncellemeler = self.cagir("getUpdates", offset=sira, timeout=50, allowed_updates=["message"])
            except requests.RequestException as e:
                print("Bağlantı hatası, 5 sn sonra tekrar:", type(e).__name__)
                time.sleep(5)
                continue
            for g in guncellemeler:
                sira = g["update_id"] + 1
                if "message" not in g:
                    continue
                try:
                    self.isle(g["message"])
                    sayac += 1
                    print(f"\rİşlenen mesaj: {sayac}", end="", flush=True)
                except Exception as e:  # tek mesajdaki hata botu durdurmasın
                    print("\nHata:", type(e).__name__, e)
                    try:
                        self.gonder(g["message"]["chat"]["id"], "Bir hata oluştu, lütfen tekrar deneyin.")
                    except Exception:
                        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    token = (os.environ.get("TELEGRAM_TOKEN") or "").strip().strip('"')
    if not token:
        sys.exit("TELEGRAM_TOKEN ortam değişkeni yok. Dosyanın başındaki kurulum adımlarına bakın.")
    Bot(token).calis()
