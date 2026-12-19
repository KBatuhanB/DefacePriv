"""Kişi 2 — FastAPI. Çalıştırma: uvicorn main:app --reload"""

from fastapi import FastAPI

app = FastAPI(title="DefacePriv")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
