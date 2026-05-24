"""Send automated notifications to Telegram on analysis/deep-dive completion."""
import os
from pathlib import Path
import requests

ROOT = Path(__file__).parent.parent.parent
VISUALIZATIONS_DIR = ROOT / "uploads" / "visualizations"


def send_message(text: str, parse_mode: str = "Markdown") -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(url, json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
        }, timeout=5)
        return resp.status_code == 200
    except Exception:
        return False


def send_photo(photo_path: str, caption: str = "", parse_mode: str = "Markdown") -> bool:
    """Send an image file to Telegram."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    try:
        with open(photo_path, "rb") as f:
            resp = requests.post(
                url,
                data={"chat_id": chat_id, "caption": caption, "parse_mode": parse_mode},
                files={"photo": f},
                timeout=10,
            )
        return resp.status_code == 200
    except Exception:
        return False


def notify_analysis_complete(filename: str, verdict: str, confidence: float, analysis_id: str, sha256: str = ""):
    """Notify when ML classification finishes — text + visualization image."""
    emoji = "🔴" if verdict == "malicious" else "🟢"
    risk = "HIGH RISK" if verdict == "malicious" and confidence > 0.9 else ""
    caption = (
        f"{emoji} *New Analysis Complete*\n\n"
        f"📄 *File:* `{filename}`\n"
        f"🏷 *Verdict:* `{verdict.upper()}`\n"
        f"📊 *Confidence:* `{confidence * 100:.1f}%`"
    )
    if risk:
        caption += f"\n⚠️ *{risk}* — Immediate review recommended"
    caption += (
        f"\n\n🔗 Analysis ID: `{analysis_id[:8]}...`\n"
        f"_Run /recent to see all recent analyses_"
    )

    # Try sending with visualization image
    viz_path = VISUALIZATIONS_DIR / f"{sha256}.png" if sha256 else None
    if viz_path and viz_path.exists():
        send_photo(str(viz_path), caption=caption)
    else:
        send_message(caption)


def notify_deep_dive_complete(filename: str, summary: str, analysis_id: str):
    """Notify when AI agent deep dive finishes."""
    short_summary = summary[:600]
    if len(summary) > 600:
        short_summary += "..."
    text = (
        f"🔬 *Deep Dive Complete*\n\n"
        f"📄 *File:* `{filename}`\n\n"
        f"🤖 *Agent Summary:*\n{short_summary}\n\n"
        f"🔗 Analysis ID: `{analysis_id[:8]}...`"
    )
    send_message(text)
