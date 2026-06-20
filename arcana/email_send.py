"""Email delivery: send the finished PDF report to the buyer.

Config via env (.env):
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD
    MAIL_FROM        e.g. "Matrix of Destiny <hello@yourdomain.com>"
    MAIL_SUBJECT_RU / MAIL_SUBJECT_EN  (optional overrides)

Without SMTP creds, send_report() runs in dry-run mode: it writes the would-be
email (incl. attachment path) to out/ and returns without sending, so the
pipeline is testable before a mail provider is connected.
"""

from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BODY = {
    "ru": (
        "Здравствуйте!\n\n"
        "Ваш персональный разбор Personal Blueprint готов — он во вложении (PDF).\n"
        "Откройте его с телефона: формат сделан под мобильный экран.\n\n"
        "С теплом,\nPRIMA ✦ KATYA"
    ),
    "en": (
        "Hello!\n\n"
        "Your personal Personal Blueprint reading is ready — it's attached (PDF).\n"
        "Open it on your phone: the format is designed for a mobile screen.\n\n"
        "Warmly,\nPRIMA ✦ KATYA"
    ),
}
SUBJECT = {
    "ru": "Ваш персональный разбор Personal Blueprint готов ✦",
    "en": "Your Personal Blueprint reading is ready ✦",
}

# Branded HTML alternative (PRIMA KATYA — green / blush / gold). Inline styles +
# table layout for broad email-client compatibility. Plain text above is the
# fallback for clients that strip HTML.
_HTML = {
    "ru": {
        "pre": "Твой персональный разбор готов",
        "eyebrow": "PERSONAL BLUEPRINT",
        "head": "Твой разбор готов",
        "lede": "25 страниц о том, как ты устроена внутри — во вложении к этому письму (PDF).",
        "tip": "Открой с телефона — формат сделан под мобильный экран.",
        "sign": "С теплом,",
        "foot": "Авторская методология · персональный разбор по дате рождения",
    },
    "en": {
        "pre": "Your personal reading is ready",
        "eyebrow": "PERSONAL BLUEPRINT",
        "head": "Your reading is ready",
        "lede": "25 pages on how you are wired inside — attached to this email (PDF).",
        "tip": "Open it on your phone — the format is built for a mobile screen.",
        "sign": "Warmly,",
        "foot": "Author's methodology · a personal reading by date of birth",
    },
}


def _html_body(lang: str) -> str:
    h = _HTML.get(lang, _HTML["en"])
    return f"""\
<!DOCTYPE html><html><body style="margin:0;padding:0;background:#F4EBE9;">
<span style="display:none;opacity:0;color:#F4EBE9;font-size:1px">{h['pre']}</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F4EBE9;padding:32px 16px;">
<tr><td align="center">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#FCFAF8;border-radius:20px;overflow:hidden;border:1px solid #E6D6D0;">
    <tr><td style="background:#01281A;padding:30px 36px;text-align:center;">
      <div style="font-family:Georgia,serif;font-size:18px;letter-spacing:3px;color:#F4EBE9;">PRIMA <span style="color:#E7D3A6;">&#10022;</span> KATYA</div>
    </td></tr>
    <tr><td style="padding:40px 36px 32px;text-align:center;font-family:Helvetica,Arial,sans-serif;">
      <div style="font-size:11px;letter-spacing:3px;color:#BF9C56;font-weight:600;">{h['eyebrow']}</div>
      <h1 style="font-family:Georgia,serif;font-weight:500;font-size:30px;line-height:1.1;color:#01281A;margin:14px 0 16px;">{h['head']}</h1>
      <p style="font-size:15px;line-height:1.7;color:#4A4640;margin:0 0 10px;">{h['lede']}</p>
      <p style="font-size:13px;line-height:1.6;color:#8A857C;margin:0 0 28px;">{h['tip']}</p>
      <div style="font-family:Georgia,serif;font-style:italic;font-size:16px;color:#01281A;">{h['sign']}</div>
      <div style="font-family:Georgia,serif;font-size:16px;letter-spacing:2px;color:#01281A;margin-top:4px;">PRIMA <span style="color:#BF9C56;">&#10022;</span> KATYA</div>
    </td></tr>
    <tr><td style="background:#1B1E1C;padding:18px 36px;text-align:center;">
      <div style="font-size:11px;color:rgba(244,235,233,.5);font-family:Helvetica,Arial,sans-serif;">{h['foot']}</div>
    </td></tr>
  </table>
</td></tr></table>
</body></html>"""


def _build_message(to_email: str, pdf_path: Path, lang: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = os.environ.get("MAIL_FROM", "Matrix of Destiny <no-reply@localhost>")
    msg["To"] = to_email
    msg["Subject"] = os.environ.get(f"MAIL_SUBJECT_{lang.upper()}",
                                    SUBJECT.get(lang, SUBJECT["en"]))
    msg.set_content(BODY.get(lang, BODY["en"]))
    msg.add_alternative(_html_body(lang), subtype="html")
    data = pdf_path.read_bytes()
    msg.add_attachment(data, maintype="application", subtype="pdf",
                       filename=pdf_path.name)
    return msg


def send_report(to_email: str, pdf_path: Path, *, lang: str = "ru") -> dict:
    """Send the report PDF. Returns a status dict. Dry-run if SMTP not configured."""
    host = os.environ.get("SMTP_HOST")
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    port = int(os.environ.get("SMTP_PORT", "587"))

    msg = _build_message(to_email, pdf_path, lang)

    if not (host and user and password):
        out = ROOT / "out" / f"email_dryrun_{to_email.replace('@', '_at_')}.txt"
        out.write_text(
            f"DRY RUN — SMTP not configured.\n"
            f"To: {to_email}\nSubject: {msg['Subject']}\n"
            f"Attachment: {pdf_path} ({pdf_path.stat().st_size} bytes)\n\n"
            f"{BODY.get(lang, BODY['en'])}\n",
            encoding="utf-8",
        )
        return {"sent": False, "dry_run": True, "to": to_email, "note": str(out)}

    context = ssl.create_default_context()
    with smtplib.SMTP(host, port) as server:
        server.starttls(context=context)
        server.login(user, password)
        server.send_message(msg)
    return {"sent": True, "dry_run": False, "to": to_email}
