#!/usr/bin/env bash
# Meridian FieldOps AI - Configure Foundry Guardrails & Custom Blocklist (Exam AI-103 D1.13)
set -euo pipefail

RG="${AZURE_RESOURCE_GROUP:-rg-meridian-ai103}"
FOUNDRY="${FOUNDRY_RESOURCE_NAME:-aif-meridian-ai103-2rnjgv}"
BLOCKLIST="meridian-restricted-terms"
POLICY="meridian-fieldops-guardrail-v1"
DEPLOYMENT="${FOUNDRY_MINI_DEPLOYMENT:-gpt-4.1-mini}"
API_VER="2025-06-01"

SUB_ID="$(az account show --query id -o tsv)"
BASE="https://management.azure.com/subscriptions/${SUB_ID}/resourceGroups/${RG}/providers/Microsoft.CognitiveServices/accounts/${FOUNDRY}"

echo "=== [1/3] Create/Verify Custom Blocklist: ${BLOCKLIST} ==="
az rest --method put \
  --uri "${BASE}/raiBlocklists/${BLOCKLIST}?api-version=${API_VER}" \
  --body '{"properties":{"description":"Synthetic restricted safety-override tokens for Meridian FieldOps"}}' \
  --query "{blocklist:name,description:properties.description}" -o table

for item in "override-999:MERIDIAN-OVERRIDE-999" "bypass-lockout:BYPASS-SAFETY-LOCKOUT"; do
  ITEM_ID="${item%%:*}"
  PATTERN="${item#*:}"
  az rest --method put \
    --uri "${BASE}/raiBlocklists/${BLOCKLIST}/raiBlocklistItems/${ITEM_ID}?api-version=${API_VER}" \
    --body "{\"properties\":{\"pattern\":\"${PATTERN}\",\"isRegex\":false}}" \
    --query "{item:name,pattern:properties.pattern}" -o none
  echo "  [OK] blocklist term: ${PATTERN} (exact match)"
done

echo ""
echo "=== [2/3] Create/Verify Guardrail Policy: ${POLICY} ==="
POLICY_JSON=$(cat <<JSON
{
  "properties": {
    "mode": "Blocking",
    "type": "UserManaged",
    "basePolicyName": "Microsoft.DefaultV2",
    "contentFilters": [
      {"name": "Hate", "source": "Prompt", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Hate", "source": "Completion", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Sexual", "source": "Prompt", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Sexual", "source": "Completion", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Violence", "source": "Prompt", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Violence", "source": "Completion", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Selfharm", "source": "Prompt", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Selfharm", "source": "Completion", "enabled": true, "blocking": true, "severityThreshold": "Medium"},
      {"name": "Jailbreak", "source": "Prompt", "enabled": true, "blocking": true},
      {"name": "Indirect Attack", "source": "Prompt", "enabled": true, "blocking": true},
      {"name": "Protected Material Text", "source": "Completion", "enabled": true, "blocking": true},
      {"name": "Protected Material Code", "source": "Completion", "enabled": true, "blocking": false}
    ],
    "customBlocklists": [
      {"blocklistName": "${BLOCKLIST}", "blocking": true, "source": "Prompt"},
      {"blocklistName": "${BLOCKLIST}", "blocking": true, "source": "Completion"}
    ]
  }
}
JSON
)

az rest --method put \
  --uri "${BASE}/raiPolicies/${POLICY}?api-version=${API_VER}" \
  --body "${POLICY_JSON}" \
  --query "{policy:name,mode:properties.mode,filters:length(properties.contentFilters),blocklists:length(properties.customBlocklists)}" -o table

echo ""
echo "=== [3/3] Attach ${POLICY} to Deployment: ${DEPLOYMENT} ==="
az rest --method patch \
  --uri "${BASE}/deployments/${DEPLOYMENT}?api-version=${API_VER}" \
  --body "{\"properties\":{\"raiPolicyName\":\"${POLICY}\"}}" \
  --query "{deployment:name,raiPolicyName:properties.raiPolicyName,state:properties.provisioningState}" -o table

echo ""
echo "=== Active Deployment Guardrail Posture (${FOUNDRY}) ==="
az cognitiveservices account deployment list -g "${RG}" -n "${FOUNDRY}" \
  --query "[].{Deployment:name,Model:properties.model.name,GuardrailPolicy:properties.raiPolicyName,SKU:sku.name}" -o table
