"""ScamShield TR API.

Çalıştırma (proje kökünden):
    uvicorn src.api.main:app --reload
Sonra tarayıcıda http://127.0.0.1:8000 (web arayüzü) ve http://127.0.0.1:8000/docs (API belgesi).

Uç noktalar:
    POST /api/analiz   {"metin": "..."}  -> karar, tür, linkler, açıklama
    GET  /api/saglik                     -> model yüklü mü?
    POST /telegram/webhook               -> Telegram botu (yalnızca sunucuda, TELEGRAM_TOKEN ve
                                            RENDER_EXTERNAL_URL/PUBLIC_URL tanımlıysa açılır)

Sunucuda bot "webhook" ile çalışır: Telegram her mesajı bu adrese gönderir, ayrı bir bot süreci
gerekmez ve uyuyan ücretsiz sunucu mesaj gelince uyanır. Kendi bilgisayarında denemek için
bot_baslat.bat (long polling) kullanılır.
"""
import hashlib
import os
import sys
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(KOK / "src" / "bot"))
import analiz  # noqa: E402
import metin_modeli  # noqa: E402  (analiz modülü src/model'i yola ekledi)

WEB = KOK / "web"

app = FastAPI(
    title="ScamShield TR",
    description="Türkçe dolandırıcılık mesajı tespiti. Mesajlar kaydedilmez.",
    version="1.0.0",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])


class Istek(BaseModel):
    metin: str = Field(..., min_length=1, max_length=analiz.MAKS_UZUNLUK,
                       examples=["Kargonuz teslim edilemedi. Adresinizi güncelleyin: ptt-teslimat-adres.xyz"])


@app.get("/api/saglik")
def saglik():
    return {"durum": "çalışıyor", "metin_modeli": metin_modeli.model_hazir()}


@app.post("/api/analiz")
def analiz_et(istek: Istek):
    # Mesaj metni loglanmaz ve saklanmaz (KVKK).
    try:
        return analiz.analiz_et(istek.metin)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# ---------------------------------------------------------------- Telegram webhook (sunucu)

TOKEN = (os.environ.get("TELEGRAM_TOKEN") or "").strip()
# Render, servisin adresini RENDER_EXTERNAL_URL olarak kendisi verir; başka sunucuda PUBLIC_URL kullanın.
GENEL_ADRES = (os.environ.get("PUBLIC_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
# Telegram her istekte bu gizli değeri başlıkta gönderir; başkası sahte istek atamaz.
GIZLI = hashlib.sha256(("scamshield:" + TOKEN).encode()).hexdigest()[:32] if TOKEN else ""

if TOKEN and GENEL_ADRES:
    from telegram_bot import Bot  # noqa: E402

    bot = Bot(TOKEN)

    @app.on_event("startup")
    def webhook_kur():
        try:
            bot.cagir("setWebhook", url=f"{GENEL_ADRES}/telegram/webhook", secret_token=GIZLI,
                      allowed_updates=["message"], drop_pending_updates=False)
            print("Telegram webhook kuruldu:", f"{GENEL_ADRES}/telegram/webhook")
        except Exception as e:  # bot kurulamasa da site çalışmaya devam etsin
            print("Telegram webhook kurulamadı:", type(e).__name__, e)

    @app.post("/telegram/webhook", include_in_schema=False)
    async def telegram_webhook(istek: Request, x_telegram_bot_api_secret_token: str = Header(default="")):
        if x_telegram_bot_api_secret_token != GIZLI:
            raise HTTPException(status_code=403)
        guncelleme = await istek.json()
        mesaj = guncelleme.get("message")
        if mesaj:
            try:
                from starlette.concurrency import run_in_threadpool
                await run_in_threadpool(bot.isle, mesaj)
            except Exception as e:  # Telegram'a hep 200 dön; yoksa aynı mesajı tekrar tekrar yollar
                print("Bot hatası:", type(e).__name__, e)
        return {"ok": True}


if WEB.exists():
    app.mount("/static", StaticFiles(directory=WEB), name="static")

    @app.get("/", include_in_schema=False)
    def ana_sayfa():
        return FileResponse(WEB / "index.html")
