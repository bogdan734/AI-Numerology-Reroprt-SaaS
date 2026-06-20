"""Landing + payment hookup (FastAPI).

Endpoints:
  GET  /healthz                 — liveness
  POST /api/preview             — synchronous: birth data -> sections JSON
                                  (for the landing to show a teaser before pay)
  POST /api/orders              — create an order, run the pipeline in background
  POST /webhooks/payment        — payment-provider webhook -> fulfill paid order

Payment is an isolated module (Lemon Squeezy for launch; Paddle swap is ~a day).
The webhook just needs: buyer email + birth date + paid=true, then it calls the
same run_order() the manual endpoint uses.

Run:  uvicorn app:app --reload
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import os

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, EmailStr, ValidationError, field_validator

from arcana.calc import calculate
from arcana.generate import DEFAULT_LANG, DEFAULT_STYLE, STYLES, generate_report
from arcana.pipeline import Order, run_order

app = FastAPI(title="Arcana Report", version="0.4.0")

# --- Security config (set in .env / host secrets) -------------------------------
# Lemon Squeezy signs every webhook with HMAC-SHA256 over the raw body using the
# signing secret you set in the store webhook settings. Reject anything that
# doesn't match — otherwise anyone who finds the URL could mint free reports.
LEMONSQUEEZY_WEBHOOK_SECRET = os.environ.get("LEMONSQUEEZY_WEBHOOK_SECRET", "")
# Admin token guards the manual /api/orders endpoint (which spends API credits).
ADMIN_API_TOKEN = os.environ.get("ADMIN_API_TOKEN", "")


def _verify_signature(raw_body: bytes, signature: str | None) -> bool:
    """Constant-time HMAC-SHA256 check of the raw request body."""
    if not LEMONSQUEEZY_WEBHOOK_SECRET or not signature:
        return False
    digest = hmac.new(
        LEMONSQUEEZY_WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(digest, signature)


class OrderIn(BaseModel):
    birth_date: dt.date            # ISO: YYYY-MM-DD
    email: EmailStr
    name: str | None = None        # used (sparingly) inside the report
    gender: str | None = None      # "male" | "female" | "x"
    style: str = DEFAULT_STYLE
    lang: str = DEFAULT_LANG        # follows the site's selected language

    @field_validator("style")
    @classmethod
    def _style_ok(cls, v: str) -> str:
        if v not in STYLES:
            raise ValueError(f"unknown style; choose from {list(STYLES)}")
        return v

    @field_validator("gender")
    @classmethod
    def _gender_ok(cls, v: str | None) -> str | None:
        if v not in (None, "male", "female", "x"):
            raise ValueError("gender must be 'male', 'female', or 'x'")
        return v


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True, "service": "arcana-report"}


@app.post("/api/preview")
def preview(order: OrderIn) -> dict:
    """Teaser: numbers + first section, no PDF/email. For the landing page."""
    matrix = calculate(order.birth_date)
    sections = generate_report(matrix, style=order.style, lang=order.lang)
    return {
        "birth_date": order.birth_date.isoformat(),
        "matrix": {z.value: a for z, a in matrix.zone_arcana().items()},
        "teaser": sections[0].to_dict() if sections else None,
        "total_sections": len(sections),
    }


def _fulfill(order: Order) -> None:
    run_order(order, send=True)


@app.post("/api/orders", status_code=202)
def create_order(order: OrderIn, bg: BackgroundTasks,
                 x_admin_token: str | None = Header(default=None)) -> dict:
    """Manual/admin order — runs the full pipeline in the background.

    Guarded by ADMIN_API_TOKEN: this endpoint spends Anthropic credits, so it
    must not be public. Real customer fulfilment goes through the verified
    payment webhook, not here.
    """
    if not ADMIN_API_TOKEN or not (x_admin_token and
                                   hmac.compare_digest(x_admin_token, ADMIN_API_TOKEN)):
        raise HTTPException(status_code=401, detail="unauthorized")
    o = Order(birth_date=order.birth_date, email=order.email,
              name=order.name, gender=order.gender,
              style=order.style, lang=order.lang)
    bg.add_task(_fulfill, o)
    return {"status": "accepted", "email": order.email,
            "birth_date": order.birth_date.isoformat()}


class PaymentWebhook(BaseModel):
    """Minimal shape we need from the provider after a successful payment.

    Map the real Lemon Squeezy / Paddle payload to this in one adapter function;
    custom checkout fields carry birth_date / style / lang.
    """
    paid: bool
    email: EmailStr
    birth_date: dt.date
    name: str | None = None
    gender: str | None = None
    style: str = DEFAULT_STYLE
    lang: str = DEFAULT_LANG


@app.post("/webhooks/payment", status_code=202)
async def payment_webhook(
    request: Request,
    bg: BackgroundTasks,
    x_signature: str | None = Header(default=None),
) -> dict:
    """Verified payment webhook → fulfil the paid order.

    1. Read the RAW body and verify the HMAC-SHA256 signature first — never
       trust an unsigned payload.
    2. Parse into PaymentWebhook (custom checkout fields carry birth_date /
       name / gender / style / lang).
    """
    raw = await request.body()
    if not _verify_signature(raw, x_signature):
        raise HTTPException(status_code=401, detail="invalid signature")
    try:
        evt = PaymentWebhook.model_validate_json(raw)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors())
    if not evt.paid:
        raise HTTPException(status_code=400, detail="payment not completed")
    o = Order(birth_date=evt.birth_date, email=evt.email,
              name=evt.name, gender=evt.gender,
              style=evt.style, lang=evt.lang)
    bg.add_task(_fulfill, o)
    return {"status": "fulfilling", "email": evt.email}
