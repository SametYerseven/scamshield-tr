"""Telegram webhook testi. Telegram'a bağlanılmaz: Bot.cagir taklit edilir, sahte token kullanılır."""
import importlib
import sys
from pathlib import Path

from fastapi.testclient import TestClient

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src" / "api"))
sys.path.insert(0, str(KOK / "src" / "bot"))


def _uygulama(monkeypatch, giden):
    import telegram_bot
    monkeypatch.setattr(telegram_bot.Bot, "cagir", lambda self, metot, **v: giden.append((metot, v)) or {})
    monkeypatch.setenv("TELEGRAM_TOKEN", "123:sahte")
    monkeypatch.setenv("PUBLIC_URL", "https://ornek.onrender.com/")
    import main
    return importlib.reload(main)


def test_webhook_kurulur_ve_mesaji_cevaplar(monkeypatch):
    giden = []
    main = _uygulama(monkeypatch, giden)
    with TestClient(main.app) as istemci:   # "with" startup'ı (setWebhook) çalıştırır
        assert giden[0][0] == "setWebhook"
        assert giden[0][1]["url"] == "https://ornek.onrender.com/telegram/webhook"
        y = istemci.post("/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token": main.GIZLI},
                         json={"update_id": 1, "message": {"chat": {"id": 42}, "text": "ptt-teslimat-adres.xyz"}})
        assert y.status_code == 200
    cevap = [v for m, v in giden if m == "sendMessage"]
    assert cevap and cevap[0]["chat_id"] == 42 and cevap[0]["text"].startswith("🔴")


def test_sahte_istek_reddedilir(monkeypatch):
    main = _uygulama(monkeypatch, [])
    with TestClient(main.app) as istemci:
        y = istemci.post("/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token": "yanlis"},
                         json={"message": {"chat": {"id": 1}, "text": "x"}})
        assert y.status_code == 403


def test_token_yoksa_webhook_kapali(monkeypatch):
    monkeypatch.delenv("TELEGRAM_TOKEN", raising=False)
    import main
    main = importlib.reload(main)
    assert TestClient(main.app).post("/telegram/webhook", json={}).status_code in (404, 405)
