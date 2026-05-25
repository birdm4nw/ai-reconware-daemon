#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# Start Cloudflare Tunnel + update Azure backend OLLAMA_BASE_URL
#
# Use this every time you need the on-premise LLM to be reachable from Azure.
# Typical use: before a demo, before running a deep dive from the cloud UI.
#
# Prerequisites:
#   - Ollama running locally with llama3.2:3b pulled
#   - cloudflared installed (brew install cloudflared)
#   - Azure CLI logged in
# ═══════════════════════════════════════════════════════════════════════════════
set -euo pipefail

RG="reconware-rg"
BACKEND_APP="reconware-backend"
BOT_APP="reconware-bot"
TUNNEL_LOG="/tmp/cloudflared.log"

# ── 1. Verify Ollama is running ──────────────────────────────────────────────
if ! curl -s -m 3 http://localhost:11434/api/tags >/dev/null; then
    echo "❌ Ollama not running on localhost:11434"
    echo "   Start it with: ollama serve"
    exit 1
fi
echo "✓ Ollama is running locally"

# ── 2. Kill any old tunnel ───────────────────────────────────────────────────
pkill -f "cloudflared tunnel --url http://localhost:11434" 2>/dev/null || true
sleep 1

# ── 3. Start new tunnel ──────────────────────────────────────────────────────
echo "▸ Starting Cloudflare tunnel..."
nohup cloudflared tunnel \
    --url http://localhost:11434 \
    --http-host-header localhost:11434 \
    --no-autoupdate \
    > "$TUNNEL_LOG" 2>&1 &
TUNNEL_PID=$!
echo "  PID: $TUNNEL_PID"

# ── 4. Wait for URL to appear in log ─────────────────────────────────────────
echo "▸ Waiting for tunnel URL..."
URL=""
for i in $(seq 1 30); do
    URL=$(grep -oE "https://[a-z0-9-]+\.trycloudflare\.com" "$TUNNEL_LOG" 2>/dev/null | head -1 || true)
    [ -n "$URL" ] && break
    sleep 1
done

if [ -z "$URL" ]; then
    echo "❌ Tunnel didn't produce a URL within 30s"
    echo "   Log: $TUNNEL_LOG"
    exit 1
fi
echo "✓ Tunnel URL: $URL"

# ── 5. Wait for tunnel to actually be reachable ──────────────────────────────
echo "▸ Waiting for tunnel to register (DNS propagation)..."
# Cloudflare DNS directly to avoid local DNS lag
CF_IP=$(dig @1.1.1.1 "${URL#https://}" +short | head -1)
if [ -z "$CF_IP" ]; then
    echo "⚠ Could not pre-resolve via 1.1.1.1, continuing anyway"
fi

for i in $(seq 1 60); do
    if [ -n "$CF_IP" ]; then
        STATUS=$(curl -s -m 5 -o /dev/null -w "%{http_code}" \
            --resolve "${URL#https://}:443:$CF_IP" \
            "$URL/api/tags" 2>/dev/null || echo 000)
    else
        STATUS=$(curl -s -m 5 -o /dev/null -w "%{http_code}" "$URL/api/tags" 2>/dev/null || echo 000)
    fi
    if [ "$STATUS" = "200" ]; then
        echo "✓ Tunnel is reachable (HTTP $STATUS)"
        break
    fi
    sleep 2
done

# ── 6. Update Azure backend ──────────────────────────────────────────────────
echo "▸ Updating Azure backend OLLAMA_BASE_URL..."
az containerapp update --name $BACKEND_APP --resource-group $RG \
    --set-env-vars "OLLAMA_BASE_URL=$URL" "OLLAMA_MODEL=llama3.2:3b" \
    --output none

if az containerapp show --name $BOT_APP --resource-group $RG >/dev/null 2>&1; then
    echo "▸ Updating Azure bot OLLAMA_BASE_URL..."
    az containerapp update --name $BOT_APP --resource-group $RG \
        --set-env-vars "OLLAMA_BASE_URL=$URL" "OLLAMA_MODEL=llama3.2:3b" \
        --output none
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✅ On-premise LLM ready"
echo "═══════════════════════════════════════════════════════════"
echo "  Tunnel URL : $URL"
echo "  Tunnel PID : $TUNNEL_PID"
echo "  Log file   : $TUNNEL_LOG"
echo ""
echo "  The Azure backend now calls your local Ollama for deep-dive summaries."
echo "  Keep this terminal open and your Mac awake during the demo."
echo "  Stop everything: pkill cloudflared"
echo "═══════════════════════════════════════════════════════════"
