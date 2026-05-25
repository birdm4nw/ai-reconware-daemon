#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# ReconWare — Quick Redeploy Script
# ═══════════════════════════════════════════════════════════════════════════════
#
# Use this after the initial deploy.sh ran successfully and you've made code
# changes you want to push to Azure.
#
# Usage:
#   ./azure/redeploy.sh frontend          # rebuild + push + update frontend only
#   ./azure/redeploy.sh backend           # rebuild + push + update backend only
#   ./azure/redeploy.sh bot               # update bot to latest backend image
#   ./azure/redeploy.sh all               # do everything
#
# Tags are auto-incremented (v1, v2, v3, ...) so Azure ALWAYS sees a new image
# and pulls it (otherwise it would use the cached :latest tag).
# ═══════════════════════════════════════════════════════════════════════════════
set -euo pipefail

# Config (must match deploy.sh)
RG="reconware-rg"
ACR_NAME="reconwareacr2026"
BACKEND_APP="reconware-backend"
FRONTEND_APP="reconware-frontend"
BOT_APP="reconware-bot"

TARGET="${1:-all}"

# Find next version tag by listing existing tags
next_tag() {
    local repo="$1"
    local last=$(az acr repository show-tags --name $ACR_NAME --repository $repo --orderby time_desc -o tsv 2>/dev/null \
                 | grep -E '^v[0-9]+$' | head -1 | sed 's/v//' || echo "0")
    last="${last:-0}"
    echo "v$((last + 1))"
}

az acr login --name $ACR_NAME

# ── Backend ──────────────────────────────────────────────────────────────────
deploy_backend() {
    local TAG=$(next_tag backend)
    echo "▸ Backend → $TAG"

    docker build --platform linux/amd64 \
        -t $ACR_NAME.azurecr.io/backend:$TAG \
        -f docker/Dockerfile.backend .
    docker push $ACR_NAME.azurecr.io/backend:$TAG

    az containerapp update --name $BACKEND_APP --resource-group $RG \
        --image $ACR_NAME.azurecr.io/backend:$TAG --output table

    # If bot was deployed with the same backend image, update it too
    if az containerapp show --name $BOT_APP --resource-group $RG >/dev/null 2>&1; then
        echo "▸ Bot piggy-backing on backend image → $TAG"
        az containerapp update --name $BOT_APP --resource-group $RG \
            --image $ACR_NAME.azurecr.io/backend:$TAG --output table
    fi
}

# ── Frontend ─────────────────────────────────────────────────────────────────
deploy_frontend() {
    local TAG=$(next_tag frontend)
    echo "▸ Frontend → $TAG"

    docker build --platform linux/amd64 \
        -t $ACR_NAME.azurecr.io/frontend:$TAG \
        -f frontend/Dockerfile.azure frontend/
    docker push $ACR_NAME.azurecr.io/frontend:$TAG

    az containerapp update --name $FRONTEND_APP --resource-group $RG \
        --image $ACR_NAME.azurecr.io/frontend:$TAG --output table
}

# ── Bot only (uses existing backend image) ───────────────────────────────────
deploy_bot() {
    # Find latest backend tag
    local TAG=$(az acr repository show-tags --name $ACR_NAME --repository backend \
                --orderby time_desc -o tsv | head -1)
    echo "▸ Bot → using existing backend:$TAG"

    az containerapp update --name $BOT_APP --resource-group $RG \
        --image $ACR_NAME.azurecr.io/backend:$TAG --output table
}

case "$TARGET" in
    frontend) deploy_frontend ;;
    backend)  deploy_backend ;;
    bot)      deploy_bot ;;
    all)
        deploy_backend
        deploy_frontend
        ;;
    *)
        echo "Usage: $0 [frontend|backend|bot|all]"
        exit 1
        ;;
esac

echo ""
echo "✅ Done."
