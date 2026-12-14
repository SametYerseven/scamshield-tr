"""ScamShield TR API.

Çalıştırma (proje kökünden):
    uvicorn src.api.main:app --reload
Sonra tarayıcıda http://127.0.0.1:8000 (web arayüzü) ve http://127.0.0.1:8000/docs (API belgesi).

Uç noktalar:
    POST /api/analiz   {"metin": "..."}  -> karar, tür, linkler, açıklama
    GET  /api/saglik                     -> model yüklü mü?
"""
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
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


if WEB.exists():
    app.mount("/static", StaticFiles(directory=WEB), name="static")

    @app.get("/", include_in_schema=False)
    def ana_sayfa():
        return FileResponse(WEB / "index.html")
