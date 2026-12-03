#!/usr/bin/env bash
# Meridian FieldOps AI — Managed Identity, Least-Privilege RBAC & Keyless Auth
# Exam AI-103 Objective D1.12 (cost-safe: $0/mo UAMI, lab publicNetworkAccess preserved)
set -euo pipefail

RG="${AZURE_RESOURCE_GROUP:-rg-meridian-ai103}"
LOC="${AZURE_REGION:-eastus2}"
FOUNDRY="${FOUNDRY_RESOURCE_NAME:-aif-meridian-ai103-2rnjgv}"
PROJECT="${FOUNDRY_PROJECT_NAME:-meridian-fieldops-proj}"
SEARCH="srch-meridian-ai103-2rnjgv"
KV="${AZURE_KEY_VAULT:-kv-meridian-2rnjgv}"
UAMI="id-meridian-agent-worker"
SUB_ID=$(az account show --query id -o tsv)

FOUNDRY_ID="/subscriptions/$SUB_ID/resourceGroups/$RG/providers/Microsoft.CognitiveServices/accounts/$FOUNDRY"
PROJ_ID="$FOUNDRY_ID/projects/$PROJECT"
SEARCH_ID="/subscriptions/$SUB_ID/resourceGroups/$RG/providers/Microsoft.Search/searchServices/$SEARCH"
KV_ID="/subscriptions/$SUB_ID/resourceGroups/$RG/providers/Microsoft.KeyVault/vaults/$KV"

echo "== 1. User-Assigned Managed Identity (\$0/mo) =="
az identity create -g "$RG" -n "$UAMI" -l "$LOC" \
  --query "{Name:name, Location:location, Type:type}" -o table
UAMI_PID=$(az identity show -g "$RG" -n "$UAMI" --query principalId -o tsv)

echo "== 2. Least-Privilege Data-Plane RBAC Assignments =="
assign_role() {
  local role="$1" scope="$2" label="$3"
  az role assignment create \
    --assignee-object-id "$UAMI_PID" \
    --assignee-principal-type ServicePrincipal \
    --role "$role" --scope "$scope" --only-show-errors >/dev/null
  printf "  [OK] %-32s -> %s\n" "$role" "$label"
}

assign_role "Foundry User"                   "$PROJ_ID"    "project/$PROJECT"
assign_role "Cognitive Services OpenAI User" "$FOUNDRY_ID" "foundry/$FOUNDRY"
assign_role "Search Index Data Reader"       "$SEARCH_ID"  "search/$SEARCH"
assign_role "Key Vault Secrets User"         "$KV_ID"      "keyvault/$KV"

echo "== 3. Enforce disableLocalAuth=true on Foundry (Keys Disabled) =="
az resource update --ids "$FOUNDRY_ID" \
  --set properties.disableLocalAuth=true \
  --query "{Name:name, DisableLocalAuth:properties.disableLocalAuth, PublicAccess:properties.publicNetworkAccess}" \
  -o table
