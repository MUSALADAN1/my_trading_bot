# backend/api_server.py
from fastapi import FastAPI
import os

# import routers (we'll create these modules next)
from backend.auth import router as auth_router
from backend.billing import router as billing_router

app = FastAPI(title="Trading Bot API")

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(billing_router, prefix="/api/billing", tags=["billing"])

@app.get("/")
async def root():
    return {"ok": True, "service": "trading-bot-api"}
