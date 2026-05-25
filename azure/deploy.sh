#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# ReconWare — Azure Container Apps Deployment Script
# ═══════════════════════════════════════════════════════════════════════════════
#
# Reproducible, idempotent deployment for $200 Azure free credits.
# Tested with az-cli 2.86.0 + Docker Desktop / Colima on Apple Silicon.
#
# Prerequisites:
#   - Azure CLI logged in (az login)
#   - Docker daemon running
#   - .env file at project root with TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
#
# Notes on free-tier limitations encountered:
#   - Container App Environments restricted in East US → use West US 2
#   - PostgreSQL Flexible Server restricted in many regions → use North Europe
#   - ACR Tasks not permitted → must build locally + docker push
#
# Usage:
#   chmod +x azure/deploy.sh && ./azure/deploy.sh
# ═══════════════════════════════════════════════════════════════════════════════
set -euo pipefail

# ── Config (edit suffixes for uniqueness) ─────────────────────────────────────
SUFFIX="2026"                       # change to your unique suffix
RG="reconware-rg"
LOCATION_CAPP="westus2"             # Container Apps region
LOCATION_PG="northeurope"           # PostgreSQL region
ACR_NAME="reconwareacr${SUFFIX}"
ENVIRONMENT="reconware-env"
BACKEND_APP="reconware-backend"
FRONTEND_APP="reconware-frontend"
BOT_APP="reconware-bot"
PG_SERVER="reconware-pg-${SUFFIX}"
PG_DB="reconware_db"
PG_USER="reconware_admin"
STORAGE_ACCOUNT="reconwarestorage${SUFFIX: -2}"  # max 24 chars, lowercase

# ── Helper: ensure command exists ────────────────────────────────────────────
require() { command -v "$1" >/dev/null || { echo "Missing: $1"; exit 1; }; }
require az
require docker
require openssl
require curl

# ── Load .env for bot tokens ─────────────────────────────────────────────────
if [ -f .env ]; then
    set -a; source .env; set +a
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ReconWare — Azure Deployment"
echo "  Resource Group : $RG"
echo "  Apps region    : $LOCATION_CAPP"
echo "  PG region      : $LOCATION_PG"
echo "═══════════════════════════════════════════════════════════"
echo ""

# ── 1. Resource Group ─────────────────────────────────────────────────────────
echo "▸ [1/10] Resource group..."
az group create --name $RG --location $LOCATION_CAPP --output none

# ── 2. Register required providers (idempotent) ───────────────────────────────
echo "▸ [2/10] Registering Azure resource providers..."
for ns in Microsoft.ContainerRegistry Microsoft.App Microsoft.OperationalInsights \
          Microsoft.DBforPostgreSQL Microsoft.Storage; do
    az provider register --namespace $ns --wait --output none &
done
wait

# ── 3. Container Registry ─────────────────────────────────────────────────────
echo "▸ [3/10] Container Registry: $ACR_NAME..."
az acr create --resource-group $RG --name $ACR_NAME --sku Basic --output none 2>/dev/null || true
az acr update --name $ACR_NAME --admin-enabled true --output none
az acr login --name $ACR_NAME

# ── 4. Build & push Docker images (local — ACR Tasks not allowed on free tier) ─
echo "▸ [4/10] Building Docker images (linux/amd64 — may take 5-10 min)..."
docker build --platform linux/amd64 \
    -t $ACR_NAME.azurecr.io/backend:latest \
    -f docker/Dockerfile.backend .
docker build --platform linux/amd64 \
    -t $ACR_NAME.azurecr.io/frontend:latest \
    -f frontend/Dockerfile.azure frontend/

echo "  → Pushing images (backend ~1.2 GB) ..."
docker push $ACR_NAME.azurecr.io/backend:latest
docker push $ACR_NAME.azurecr.io/frontend:latest

# ── 5. PostgreSQL Flexible Server ─────────────────────────────────────────────
echo "▸ [5/10] PostgreSQL Flexible Server..."
PG_PASSWORD=$(openssl rand -base64 24 | tr -d '=+/')
echo ""
echo "  ⚠ PostgreSQL password (SAVE THIS):"
echo "    $PG_PASSWORD"
echo ""

if ! az postgres flexible-server show -g $RG -n $PG_SERVER >/dev/null 2>&1; then
    az postgres flexible-server create \
        --resource-group $RG \
        --name $PG_SERVER \
        --location $LOCATION_PG \
        --admin-user $PG_USER \
        --admin-password "$PG_PASSWORD" \
        --sku-name Standard_B1ms \
        --tier Burstable \
        --storage-size 32 \
        --version 16 \
        --public-access 0.0.0.0 \
        --yes \
        --output none
    az postgres flexible-server db create \
        --resource-group $RG \
        --server-name $PG_SERVER \
        --database-name $PG_DB \
        --output none
fi

# Allow Azure services + local IP through firewall
az postgres flexible-server firewall-rule create \
    --resource-group $RG --name $PG_SERVER \
    --rule-name AllowAzureServices \
    --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0 \
    --output none 2>/dev/null || true

MY_IP=$(curl -s ifconfig.me)
az postgres flexible-server firewall-rule create \
    --resource-group $RG --name $PG_SERVER \
    --rule-name AllowMyIP \
    --start-ip-address $MY_IP --end-ip-address $MY_IP \
    --output none 2>/dev/null || true

DATABASE_URL="postgresql://${PG_USER}:${PG_PASSWORD}@${PG_SERVER}.postgres.database.azure.com:5432/${PG_DB}?sslmode=require"

# ── 6. Blob Storage ──────────────────────────────────────────────────────────
echo "▸ [6/10] Blob Storage..."
az storage account create \
    --name $STORAGE_ACCOUNT --resource-group $RG \
    --location $LOCATION_CAPP --sku Standard_LRS \
    --output none 2>/dev/null || true

az storage container create \
    --name binaries --account-name $STORAGE_ACCOUNT \
    --output none 2>/dev/null || true

STORAGE_CONN=$(az storage account show-connection-string \
    --name $STORAGE_ACCOUNT --resource-group $RG \
    --query connectionString -o tsv)

# ── 7. Container Apps Environment ─────────────────────────────────────────────
echo "▸ [7/10] Container Apps Environment..."
az containerapp env create \
    --name $ENVIRONMENT --resource-group $RG \
    --location $LOCATION_CAPP --output none 2>/dev/null || true

# ── 8. Backend Container App ─────────────────────────────────────────────────
echo "▸ [8/10] Deploying backend..."
SECRET_KEY=$(openssl rand -base64 32)
ACR_PASS=$(az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv)

az containerapp create \
    --name $BACKEND_APP --resource-group $RG \
    --environment $ENVIRONMENT \
    --image $ACR_NAME.azurecr.io/backend:latest \
    --registry-server $ACR_NAME.azurecr.io \
    --registry-username $ACR_NAME \
    --registry-password "$ACR_PASS" \
    --cpu 1.0 --memory 2Gi \
    --min-replicas 1 --max-replicas 2 \
    --ingress external --target-port 5000 \
    --env-vars \
        FLASK_ENV=production \
        "DATABASE_URL=$DATABASE_URL" \
        "AZURE_STORAGE_CONNECTION_STRING=$STORAGE_CONN" \
        AZURE_BLOB_CONTAINER=binaries \
        "SECRET_KEY=$SECRET_KEY" \
        "TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN:-}" \
        "TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}" \
    --output none 2>/dev/null || \
az containerapp update --name $BACKEND_APP --resource-group $RG \
    --image $ACR_NAME.azurecr.io/backend:latest --output none

BACKEND_FQDN=$(az containerapp show --name $BACKEND_APP --resource-group $RG \
    --query "properties.configuration.ingress.fqdn" -o tsv)

# ── 9. Frontend Container App ────────────────────────────────────────────────
echo "▸ [9/10] Deploying frontend..."
# Regenerate nginx.azure.conf with actual backend FQDN
cat > frontend/nginx.azure.conf << NGINXEOF
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    resolver 168.63.129.16 ipv6=off valid=30s;

    location /api/ {
        set \$backend "$BACKEND_FQDN";
        proxy_pass https://\$backend\$request_uri;
        proxy_set_header Host \$backend;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 300s;
        proxy_connect_timeout 60s;
        proxy_ssl_server_name on;
        proxy_ssl_name \$backend;
        client_max_body_size 50M;
    }

    location / {
        try_files \$uri \$uri/ /index.html;
    }

    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff2?)\$ {
        expires 7d;
        add_header Cache-Control "public, immutable";
    }
}
NGINXEOF

# Rebuild frontend with the actual backend URL baked in
docker build --platform linux/amd64 \
    -t $ACR_NAME.azurecr.io/frontend:latest \
    -f frontend/Dockerfile.azure frontend/
docker push $ACR_NAME.azurecr.io/frontend:latest

az containerapp create \
    --name $FRONTEND_APP --resource-group $RG \
    --environment $ENVIRONMENT \
    --image $ACR_NAME.azurecr.io/frontend:latest \
    --registry-server $ACR_NAME.azurecr.io \
    --registry-username $ACR_NAME \
    --registry-password "$ACR_PASS" \
    --cpu 0.25 --memory 0.5Gi \
    --min-replicas 0 --max-replicas 1 \
    --ingress external --target-port 80 \
    --output none 2>/dev/null || \
az containerapp update --name $FRONTEND_APP --resource-group $RG \
    --image $ACR_NAME.azurecr.io/frontend:latest --output none

FRONTEND_FQDN=$(az containerapp show --name $FRONTEND_APP --resource-group $RG \
    --query "properties.configuration.ingress.fqdn" -o tsv)

# ── 10. Telegram Bot Container App (reuses backend image) ────────────────────
echo "▸ [10/10] Deploying Telegram bot..."

if [ -n "${TELEGRAM_BOT_TOKEN:-}" ] && [ -n "${BOT_TOTP_SECRET:-}" ]; then
    az containerapp create \
        --name $BOT_APP --resource-group $RG \
        --environment $ENVIRONMENT \
        --image $ACR_NAME.azurecr.io/backend:latest \
        --registry-server $ACR_NAME.azurecr.io \
        --registry-username $ACR_NAME \
        --registry-password "$ACR_PASS" \
        --cpu 0.5 --memory 1Gi \
        --min-replicas 1 --max-replicas 1 \
        --command "python -m telegram_bot.bot" \
        --env-vars \
            "BACKEND_URL=https://$BACKEND_FQDN" \
            "TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN" \
            "TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}" \
            "BOT_USERNAME=${BOT_USERNAME:-admin}" \
            "BOT_PASSWORD=${BOT_PASSWORD:-}" \
            "BOT_TOTP_SECRET=$BOT_TOTP_SECRET" \
        --output none 2>/dev/null || true
else
    echo "  ↳ Skipping bot (TELEGRAM_BOT_TOKEN or BOT_TOTP_SECRET missing in .env)"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✅ Deployment Complete!"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "  Frontend  : https://$FRONTEND_FQDN"
echo "  Backend   : https://$BACKEND_FQDN"
echo "  Database  : $PG_SERVER.postgres.database.azure.com"
echo ""
echo "  Next steps:"
echo "  1. Run DB migrations from your local venv:"
echo "       source venv/bin/activate"
echo "       FLASK_APP=backend.app:create_app DATABASE_URL='$DATABASE_URL' flask db upgrade"
echo ""
echo "  2. Create admin user:"
echo "       FLASK_APP=backend.app:create_app DATABASE_URL='$DATABASE_URL' \\"
echo "         python create_user.py --username admin --password <your-pw>"
echo ""
echo "  3. Scan the generated totp_qr_admin.png with Google Authenticator"
echo ""
echo "  Cleanup (destroys everything):"
echo "       az group delete -n $RG --yes --no-wait"
echo "═══════════════════════════════════════════════════════════"
