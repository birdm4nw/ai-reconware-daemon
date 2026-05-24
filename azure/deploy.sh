#!/bin/bash
# ReconWare — Azure Container Apps Deployment
# Requires: Azure CLI, Docker
# Budget-optimized for $200 free credits

set -e

# ── Config ──────────────────────────────────────────────────────────────────
RG="reconware-rg"
LOCATION="eastus"
ACR_NAME="reconwareacr"          # must be globally unique
ENVIRONMENT="reconware-env"
BACKEND_APP="reconware-backend"
FRONTEND_APP="reconware-frontend"
PG_SERVER="reconware-pg"
PG_DB="reconware_db"
PG_USER="reconware_admin"
STORAGE_ACCOUNT="reconwarestorage"  # must be globally unique, lowercase

echo "=== ReconWare Azure Deployment ==="
echo "Resource Group: $RG | Location: $LOCATION"

# ── 1. Resource Group ────────────────────────────────────────────────────────
az group create --name $RG --location $LOCATION

# ── 2. Azure Container Registry ──────────────────────────────────────────────
az acr create --resource-group $RG --name $ACR_NAME --sku Basic
az acr login --name $ACR_NAME

# ── 3. Build & push images ────────────────────────────────────────────────────
docker build -t $ACR_NAME.azurecr.io/backend:latest -f docker/Dockerfile.backend .
docker build -t $ACR_NAME.azurecr.io/frontend:latest frontend/
docker push $ACR_NAME.azurecr.io/backend:latest
docker push $ACR_NAME.azurecr.io/frontend:latest

# ── 4. PostgreSQL Flexible Server (Burstable B1ms — cheapest) ─────────────────
PG_PASSWORD=$(openssl rand -base64 24)
echo "PostgreSQL password: $PG_PASSWORD  ← SAVE THIS"

az postgres flexible-server create \
  --resource-group $RG \
  --name $PG_SERVER \
  --location $LOCATION \
  --admin-user $PG_USER \
  --admin-password "$PG_PASSWORD" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32 \
  --version 16 \
  --public-access 0.0.0.0

az postgres flexible-server db create \
  --resource-group $RG \
  --server-name $PG_SERVER \
  --database-name $PG_DB

DATABASE_URL="postgresql://${PG_USER}:${PG_PASSWORD}@${PG_SERVER}.postgres.database.azure.com:5432/${PG_DB}?sslmode=require"

# ── 5. Azure Blob Storage ─────────────────────────────────────────────────────
az storage account create \
  --name $STORAGE_ACCOUNT \
  --resource-group $RG \
  --location $LOCATION \
  --sku Standard_LRS

az storage container create \
  --name binaries \
  --account-name $STORAGE_ACCOUNT

STORAGE_CONN=$(az storage account show-connection-string \
  --name $STORAGE_ACCOUNT \
  --resource-group $RG \
  --query connectionString -o tsv)

# ── 6. Container Apps Environment ─────────────────────────────────────────────
az containerapp env create \
  --name $ENVIRONMENT \
  --resource-group $RG \
  --location $LOCATION

# ── 7. Backend Container App ──────────────────────────────────────────────────
ACR_PASS=$(az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv)

az containerapp create \
  --name $BACKEND_APP \
  --resource-group $RG \
  --environment $ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/backend:latest \
  --registry-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_NAME \
  --registry-password "$ACR_PASS" \
  --cpu 0.5 --memory 1Gi \
  --min-replicas 0 --max-replicas 2 \
  --ingress external --target-port 5000 \
  --env-vars \
    FLASK_ENV=production \
    DATABASE_URL="$DATABASE_URL" \
    AZURE_STORAGE_CONNECTION_STRING="$STORAGE_CONN" \
    AZURE_BLOB_CONTAINER=binaries \
    SECRET_KEY="$(openssl rand -base64 32)" \
    TELEGRAM_BOT_TOKEN="$TELEGRAM_BOT_TOKEN" \
    TELEGRAM_CHAT_ID="$TELEGRAM_CHAT_ID"

BACKEND_URL=$(az containerapp show \
  --name $BACKEND_APP \
  --resource-group $RG \
  --query "properties.configuration.ingress.fqdn" -o tsv)

echo "Backend URL: https://$BACKEND_URL"

# ── 8. Frontend Container App ─────────────────────────────────────────────────
az containerapp create \
  --name $FRONTEND_APP \
  --resource-group $RG \
  --environment $ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/frontend:latest \
  --registry-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_NAME \
  --registry-password "$ACR_PASS" \
  --cpu 0.25 --memory 0.5Gi \
  --min-replicas 0 --max-replicas 1 \
  --ingress external --target-port 80

FRONTEND_URL=$(az containerapp show \
  --name $FRONTEND_APP \
  --resource-group $RG \
  --query "properties.configuration.ingress.fqdn" -o tsv)

echo ""
echo "=== Deployment Complete ==="
echo "Frontend: https://$FRONTEND_URL"
echo "Backend:  https://$BACKEND_URL"
echo "Run DB migrations: flask db upgrade"
