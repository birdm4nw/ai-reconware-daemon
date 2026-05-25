"""
ReconWare Telegram Bot
Natural language queries + automated notifications about malware analyses.

Setup: set TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, and BACKEND_URL env vars.
"""
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent.parent / ".env")

import requests
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes,
)

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:5001")
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")

# Internal JWT for bot → backend communication
_bot_token_cache: str = ""


def get_bot_jwt() -> str:
    """Get a JWT token for the bot to access protected endpoints."""
    global _bot_token_cache
    if _bot_token_cache:
        # Quick validation — if it works, reuse
        try:
            resp = requests.get(
                f"{BACKEND_URL}/api/me",
                headers={"Authorization": f"Bearer {_bot_token_cache}"},
                timeout=5,
            )
            if resp.status_code == 200:
                return _bot_token_cache
        except Exception:
            pass

    # Get new token via credentials + TOTP
    import pyotp
    totp_secret = os.environ.get("BOT_TOTP_SECRET", "")
    bot_user = os.environ.get("BOT_USERNAME", "admin")
    bot_pass = os.environ.get("BOT_PASSWORD", "")

    if not totp_secret or not bot_pass:
        return ""

    try:
        totp_code = pyotp.TOTP(totp_secret).now()
        # Step 1: credentials
        r1 = requests.post(
            f"{BACKEND_URL}/api/auth/credentials",
            json={"username": bot_user, "password": bot_pass},
            timeout=10,
        )
        if r1.status_code != 200:
            return ""
        pre_token = r1.json()["pre_auth_token"]
        # Step 2: TOTP
        r2 = requests.post(
            f"{BACKEND_URL}/api/auth/totp",
            json={"pre_auth_token": pre_token, "totp_code": totp_code},
            timeout=10,
        )
        if r2.status_code != 200:
            return ""
        _bot_token_cache = r2.json()["token"]
        return _bot_token_cache
    except Exception:
        return ""


def api(path: str, params: dict = None) -> dict:
    """Call backend API with JWT auth."""
    headers = {}
    token = get_bot_jwt()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = requests.get(
            f"{BACKEND_URL}/api{path}",
            params=params,
            headers=headers,
            timeout=15,
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def call_ollama(prompt: str) -> str:
    """Use Ollama to generate a natural language response."""
    system = (
        "You are ReconWare Bot, a concise malware analysis assistant on Telegram. "
        "You receive system data and a user question. Respond in 2-4 sentences, "
        "be direct and informative. Use emojis sparingly. "
        "If data shows malicious findings, highlight the risk. "
        "Answer in the same language the user writes in."
    )
    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]
    except Exception:
        return ""


# ─── Command Handlers ────────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡 *ReconWare Bot*\n\n"
        "I can answer questions about your malware analyses in natural language.\n\n"
        "*Commands:*\n"
        "/recent — Last 5 analyses\n"
        "/week — This week's summary\n"
        "/findings — System stats\n"
        "/status — System health\n\n"
        "Or just type a question like:\n"
        '_"How many malicious files this week?"_\n'
        '_"Tell me about the last scan"_\n'
        '_"Give me a summary of all diagnostics"_',
        parse_mode="Markdown",
    )


async def recent(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = api("/reports", {"per_page": 5})
    if "error" in data:
        await update.message.reply_text(f"Error: {data['error']}")
        return
    analyses = data.get("analyses", [])
    if not analyses:
        await update.message.reply_text("No analyses found yet.")
        return
    lines = ["*Recent Analyses:*\n"]
    for a in analyses:
        emoji = "🔴" if a["verdict"] == "malicious" else "🟢"
        conf = a["confidence"] * 100
        lines.append(
            f"{emoji} `{a.get('filename', 'unknown')[:35]}`\n"
            f"   {a['verdict'].upper()} — {conf:.0f}% confidence\n"
            f"   {a['created_at'][:10]}\n"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def week(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = api("/reports/week")
    analyses = data.get("week_analyses", [])
    count = len(analyses)
    malicious = sum(1 for a in analyses if a["verdict"] == "malicious")
    benign = count - malicious
    text = (
        f"📊 *This Week*\n\n"
        f"Total: `{count}` analyses\n"
        f"🔴 Malicious: `{malicious}`\n"
        f"🟢 Benign: `{benign}`\n"
    )
    if analyses:
        text += f"\n*Latest:*\n"
        for a in analyses[:3]:
            emoji = "🔴" if a["verdict"] == "malicious" else "🟢"
            text += f"{emoji} `{a.get('filename', '?')[:30]}` — {a['confidence']*100:.0f}%\n"
    await update.message.reply_text(text, parse_mode="Markdown")


async def findings_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = api("/findings")
    if "error" in data:
        await update.message.reply_text(f"Error: {data['error']}")
        return
    rate = data.get("malicious_rate", 0) * 100
    await update.message.reply_text(
        f"📈 *System Findings*\n\n"
        f"Total analyses: `{data.get('total_analyses', 0)}`\n"
        f"🔴 Malicious: `{data.get('malicious', 0)}` ({rate:.1f}%)\n"
        f"🟢 Benign: `{data.get('benign', 0)}`\n"
        f"🔬 Deep dives: `{data.get('deep_dives_count', 0)}`\n"
        f"📅 This week: `{data.get('week_total', 0)}` analyses\n"
        f"📊 Avg confidence: `{data.get('avg_confidence', 0)*100:.1f}%`\n",
        parse_mode="Markdown",
    )


async def status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = api("/health")
    emoji = "✅" if data.get("status") == "ok" else "⚠️"
    await update.message.reply_text(
        f"{emoji} *System Status*\n\n"
        f"Service: `{data.get('status', 'unknown')}`\n"
        f"Database: `{data.get('database', 'unknown')}`\n",
        parse_mode="Markdown",
    )


# ─── Natural Language Handler ────────────────────────────────────

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle free-form text messages using Ollama for natural language understanding."""
    user_msg = update.message.text.strip()
    if not user_msg:
        return

    await update.message.chat.send_action("typing")

    # Gather context from backend
    findings_data = api("/findings")
    recent_data = api("/reports", {"per_page": 5})
    week_data = api("/reports/week")

    # Build context for the LLM
    context_parts = []

    if "error" not in findings_data:
        context_parts.append(
            f"SYSTEM STATS: {findings_data.get('total_analyses', 0)} total analyses, "
            f"{findings_data.get('malicious', 0)} malicious ({findings_data.get('malicious_rate', 0)*100:.1f}%), "
            f"{findings_data.get('benign', 0)} benign, "
            f"{findings_data.get('deep_dives_count', 0)} deep dives, "
            f"this week: {findings_data.get('week_total', 0)} analyses, "
            f"avg confidence: {findings_data.get('avg_confidence', 0)*100:.1f}%."
        )

    if "error" not in recent_data:
        analyses = recent_data.get("analyses", [])
        if analyses:
            recent_lines = []
            for a in analyses[:5]:
                recent_lines.append(
                    f"- {a.get('filename', 'unknown')}: {a['verdict']} "
                    f"({a['confidence']*100:.0f}% confidence, {a['created_at'][:10]})"
                )
            context_parts.append("RECENT ANALYSES:\n" + "\n".join(recent_lines))

    if "error" not in week_data:
        week_analyses = week_data.get("week_analyses", [])
        week_mal = sum(1 for a in week_analyses if a["verdict"] == "malicious")
        context_parts.append(
            f"THIS WEEK: {len(week_analyses)} analyses, {week_mal} malicious, "
            f"{len(week_analyses) - week_mal} benign."
        )

    context = "\n\n".join(context_parts)
    prompt = f"System data:\n{context}\n\nUser question: {user_msg}"

    # Try Ollama first
    llm_response = call_ollama(prompt)

    if llm_response:
        await update.message.reply_text(llm_response)
    else:
        # Fallback: keyword-based response
        await fallback_response(update, user_msg, findings_data, recent_data)


async def fallback_response(update, user_msg, findings_data, recent_data):
    """Simple keyword matching when Ollama is unavailable."""
    msg_lower = user_msg.lower()

    if any(w in msg_lower for w in ["last", "latest", "recent", "ultimo", "último", "escaneo", "scan"]):
        analyses = recent_data.get("analyses", [])
        if analyses:
            a = analyses[0]
            emoji = "🔴" if a["verdict"] == "malicious" else "🟢"
            await update.message.reply_text(
                f"{emoji} *Last analysis:*\n\n"
                f"File: `{a.get('filename', 'unknown')}`\n"
                f"Verdict: *{a['verdict'].upper()}*\n"
                f"Confidence: `{a['confidence']*100:.1f}%`\n"
                f"Date: {a['created_at'][:10]}",
                parse_mode="Markdown",
            )
        else:
            await update.message.reply_text("No analyses found yet.")

    elif any(w in msg_lower for w in ["summary", "resumen", "all", "todos", "total", "stats", "estadísticas"]):
        if "error" not in findings_data:
            rate = findings_data.get("malicious_rate", 0) * 100
            await update.message.reply_text(
                f"📊 *Summary:*\n\n"
                f"Total: `{findings_data.get('total_analyses', 0)}` analyses\n"
                f"🔴 Malicious: `{findings_data.get('malicious', 0)}` ({rate:.1f}%)\n"
                f"🟢 Benign: `{findings_data.get('benign', 0)}`\n"
                f"🔬 Deep dives: `{findings_data.get('deep_dives_count', 0)}`",
                parse_mode="Markdown",
            )
        else:
            await update.message.reply_text("Could not reach the backend.")

    elif any(w in msg_lower for w in ["help", "ayuda", "qué puedes", "what can"]):
        await start(update, None)

    else:
        await update.message.reply_text(
            "I can answer questions about your analyses. Try asking:\n\n"
            '• _"Tell me about the last scan"_\n'
            '• _"Give me a summary of all diagnostics"_\n'
            '• _"How many malicious files this week?"_\n\n'
            "Or use /recent, /week, /findings, /status",
            parse_mode="Markdown",
        )


# ─── Main ────────────────────────────────────────────────────────

def _steal_polling_lock():
    """
    Before starting polling, force-clear any stale getUpdates session held by a
    previous bot instance. This avoids "Conflict: terminated by other
    getUpdates request" loops that happen during container rolling deploys.
    """
    import time
    for attempt in range(3):
        try:
            # Delete any webhook + drop pending updates
            r1 = requests.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook",
                params={"drop_pending_updates": "true"},
                timeout=10,
            )
            # Calling getUpdates with offset=-1 timeout=0 reclaims the polling lock
            r2 = requests.get(
                f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates",
                params={"offset": -1, "timeout": 0},
                timeout=10,
            )
            print(f"[startup] Lock-steal attempt {attempt+1}: webhook={r1.status_code}, getUpdates={r2.status_code}", flush=True)
            if r1.status_code == 200 and r2.status_code == 200:
                return
        except Exception as e:
            print(f"[startup] Lock-steal attempt {attempt+1} failed: {e}", flush=True)
        time.sleep(3)


def main():
    if not BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not set", flush=True)
        sys.exit(1)

    # Force-clear any previous polling session before starting
    _steal_polling_lock()

    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("recent", recent))
    app.add_handler(CommandHandler("week", week))
    app.add_handler(CommandHandler("findings", findings_cmd))
    app.add_handler(CommandHandler("status", status))

    # Natural language messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("ReconWare Bot started. Polling...", flush=True)
    # drop_pending_updates discards anything that piled up while we were down,
    # avoiding a burst of replies on startup
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
