#!/usr/bin/env bash
set -euo pipefail

RG="${AZURE_RESOURCE_GROUP:-rg-meridian-ai103}"
ACC="${FOUNDRY_RESOURCE_NAME:-<your-foundry-resource>}"

if [[ "$ACC" == "<your-foundry-resource>" ]]; then
  echo "Set FOUNDRY_RESOURCE_NAME to your Microsoft Foundry resource name before running." >&2
  exit 1
fi

echo "[1/3] Deploying gpt-4.1 (Regional Standard, 30K TPM)..."
az cognitiveservices account deployment create -g "$RG" -n "$ACC" \
  --deployment-name gpt-4.1 --model-name gpt-4.1 --model-version 2025-04-14 \
  --model-format OpenAI --sku-name Standard --sku-capacity 30 --output none

echo "[2/3] Deploying gpt-4.1-mini (GlobalStandard, 50K TPM)..."
az cognitiveservices account deployment create -g "$RG" -n "$ACC" \
  --deployment-name gpt-4.1-mini --model-name gpt-4.1-mini --model-version 2025-04-14 \
  --model-format OpenAI --sku-name GlobalStandard --sku-capacity 50 --output none

echo "[3/3] Deploying text-embedding-3-large (Regional Standard, 120K TPM)..."
az cognitiveservices account deployment create -g "$RG" -n "$ACC" \
  --deployment-name text-embedding-3-large --model-name text-embedding-3-large \
  --model-version 1 --model-format OpenAI --sku-name Standard --sku-capacity 120 --output none

# Tip: Production PTU deployments add --spillover-deployment-name gpt-4.1 for burst overflow
echo "[DONE] 3 live CLI deployments ready."
