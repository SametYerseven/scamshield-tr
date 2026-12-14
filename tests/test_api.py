"""API ve analiz testleri:  python -m pytest tests

Metin modeli dosyası (modeller/dolandiricilik_lr.joblib) yoksa modele bağlı testler atlanır;
link ve kural testleri her durumda çalışır. USOM'a bağlanılmaz (usom=False).
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src" / "api"))
import analiz  # noqa: E402
import metin_modeli  # noqa: E402
from main import app  # noqa: E402

istemci = TestClient(app)
model_gerekli = pytest.mark.skipif(not metin_modeli.model_hazir(), reason="metin modeli eğitilmemiş")


def test_saglik():
    y = istemci.get("/api/saglik")
    assert y.status_code == 200 and y.json()["durum"] == "çalışıyor"


def test_bos_mesaj_reddedilir():
    assert istemci.post("/api/analiz", json={"metin": ""}).status_code == 422


def test_cok_uzun_mesaj_reddedilir():
    assert istemci.post("/api/analiz", json={"metin": "a" * 5000}).status_code == 422


def test_ana_sayfa():
    y = istemci.get("/")
    assert y.status_code == 200 and "ScamShield" in y.text


def test_marka_taklidi_link_tehlikeli():
    s = analiz.analiz_et("Kargonuz teslim edilemedi: ptt-teslimat-adres.xyz", usom=False)
    assert s["karar"] == "tehlikeli"
    assert s["linkler"][0]["marka_taklidi"] == "PTT"
    assert s["aciklama"]["oneriler"], "tehlikeli mesajda öneri olmalı"


def test_resmi_link_risk_dusuk():
    s = analiz.analiz_et("Başvurunuz için https://www.turkiye.gov.tr adresine girin", usom=False)
    assert s["linkler"][0]["risk"] == "düşük"


def test_iban_sebeplere_eklenir():
    s = analiz.analiz_et("Kargo ücreti için TR12 0006 4000 0011 2345 6789 01 hesabına ödeyin ptt-kargo.xyz", usom=False)
    assert any("IBAN" in x for x in s["aciklama"]["sebepler"])


def test_metin_olarak_cikti():
    s = analiz.analiz_et("ptt-teslimat-adres.xyz", usom=False)
    assert analiz.metin_olarak(s).startswith("🔴")


@model_gerekli
@pytest.mark.parametrize("mesaj", [
    "Hakkınızda icra takibi başlatılmıştır. Dosyanızı görüntülemek için tıklayınız: e-devlet-icra.online",
    "Anne telefonum bozuldu bu yeni numaram, acil 2000 TL lazım",
])
def test_dolandiricilik_yakalanir(mesaj):
    assert analiz.analiz_et(mesaj, usom=False)["karar"] != "güvenli"


@model_gerekli
def test_normal_mesaj_guvenli():
    s = analiz.analiz_et("Akşam yemeğe geliyor musun?", usom=False)
    assert s["karar"] == "güvenli" and s["tur"] is None
