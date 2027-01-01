"""SQL Injection tespit servisi (FastAPI)."""
import json
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.gecmis import Gecmis
from sqli.tespit import SEVIYELER, Dedektor

KOK = Path(__file__).resolve().parent.parent
EN_UZUN = 5000

dedektor = Dedektor(KOK / "modeller" / "en_iyi_model.joblib")
metrikler = json.loads((KOK / "modeller" / "metrikler.json").read_text(encoding="utf-8"))
gecmis = Gecmis(os.environ.get("SQLI_GECMIS", KOK / "gecmis.db"))

app = FastAPI(title="SQL Injection Tespit API", version="1.0")


class Istek(BaseModel):
    sorgu: str = Field(min_length=1, max_length=EN_UZUN)


@app.middleware("http")
async def guvenlik_basliklari(request: Request, call_next):
    yanit = await call_next(request)
    yanit.headers["X-Content-Type-Options"] = "nosniff"
    if not request.url.path.startswith(("/docs", "/openapi")):
        yanit.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
        yanit.headers["Cache-Control"] = "no-cache"
    return yanit


@app.exception_handler(RequestValidationError)
async def gecersiz_istek(_, __):
    return JSONResponse({"detail": f"Geçersiz istek. Sorgu 1-{EN_UZUN} karakter olmalıdır."}, status_code=422)


@app.post("/api/analiz")
def analiz(istek: Istek):
    """Tam analiz: karar, güven, tehlike seviyesi ve şüpheli unsurlar. Geçmişe kaydedilir."""
    if not istek.sorgu.strip():
        raise HTTPException(422, "Sorgu boş olamaz.")
    sonuc = dedektor.analiz(istek.sorgu)
    sonuc["model"] = metrikler["secilen"]
    kayit_id, zaman = gecmis.ekle(sonuc)
    return sonuc | {"id": kayit_id, "zaman": zaman}


@app.post("/api/on-kontrol")
def on_kontrol(istek: Istek):
    """Yazarken çağrılan hafif kontrol. Kaydedilmez."""
    return dedektor.on_kontrol(istek.sorgu)


@app.get("/api/gecmis")
def gecmis_listele(ara: str = Query("", max_length=200), tur: Literal["hepsi", "saldiri", "temiz"] = "hepsi",
                   limit: int = Query(50, ge=1, le=200), atla: int = Query(0, ge=0)):
    return gecmis.listele(ara, tur, limit, atla)


@app.get("/api/gecmis/{kayit_id}")
def gecmis_getir(kayit_id: int):
    kayit = gecmis.getir(kayit_id)
    if kayit is None:
        raise HTTPException(404, "Kayıt bulunamadı.")
    return kayit


@app.delete("/api/gecmis")
def gecmis_temizle():
    return {"silinen": gecmis.temizle()}


@app.get("/api/modeller")
def modeller():
    """Karşılaştırılan tüm modellerin performans metrikleri."""
    return metrikler


@app.get("/api/saglik")
def saglik():
    return {"durum": "çalışıyor", "model": metrikler["secilen"], "seviyeler": SEVIYELER}


app.mount("/", StaticFiles(directory=KOK / "frontend", html=True), name="arayuz")
