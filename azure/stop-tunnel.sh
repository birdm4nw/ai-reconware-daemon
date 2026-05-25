#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# Stop Cloudflare Tunnel + revert Azure backend to "no LLM" state
#
# Run this when you're done demoing. It:
#   1. Kills the cloudflared tunnel (so nothing public points at your Mac)
#   2. Points the Azure backend at a non-routable URL so deep-dive falls back
#      to static-analysis-only (graceful fallback already implemented).
#
# After this, the Azure platform keeps working — just without the LLM summary.
# ═══════════════════════════════════════════════════════════════════════════════
set -euo pipefail

RG="reconware-rg"
BACKEND_APP="reconware-backend"
BOT_APP="reconware-bot"

# ── 1. Kill any cloudflared tunnel pointing at Ollama ────────────────────────
echo "▸ Killing local cloudflared tunnel..."
if pkill -f "cloudflared tunnel --url http://localhost:11434" 2>/dev/null; then
    echo "  ✓ Tunnel process killed"
else
    echo "  ℹ No tunnel was running"
fi

# ── 2. Point Azure backend at a non-routable URL ─────────────────────────────
# Use http://disabled so requests fail fast (DNS error in <1s) instead of
# timing out for 60s. The backend's call_ollama() catches all exceptions and
# returns "" → deep-dive falls back to static analysis with no LLM summary.
DISABLED_URL="http://ollama-disabled.local"

echo "▸ Reverting backend OLLAMA_BASE_URL..."
az containerapp update --name $BACKEND_APP --resource-group $RG \
    --set-env-vars "OLLAMA_BASE_URL=$DISABLED_URL" \
    --output none
echo "  ✓ Backend reverted"

if az containerapp show --name $BOT_APP --resource-group $RG >/dev/null 2>&1; then
    echo "▸ Reverting bot OLLAMA_BASE_URL..."
    az containerapp update --name $BOT_APP --resource-group $RG \
        --set-env-vars "OLLAMA_BASE_URL=$DISABLED_URL" \
        --output none
    echo "  ✓ Bot reverted"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✅ On-premise LLM bridge stopped"
echo "═══════════════════════════════════════════════════════════"
echo "  - No public URL points at your Mac anymore."
echo "  - Azure platform keeps working (deep-dive shows static analysis"
echo "    only; UI displays 'LLM unavailable' which is the documented"
echo "    graceful fallback)."
echo "  - To bring it back up: ./azure/start-tunnel.sh"
echo "═══════════════════════════════════════════════════════════"
