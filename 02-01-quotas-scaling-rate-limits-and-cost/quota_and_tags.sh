#!/usr/bin/env bash
# Meridian FieldOps AI - Quota Inspection, Spillover Reference & Cost Tagging
# Exam AI-103 Domain 1.9: Manage quotas, scaling, rate limits, and cost footprints
set -euo pipefail

RG="${AZURE_RESOURCE_GROUP:-rg-meridian-ai103}"
ACC="${FOUNDRY_RESOURCE_NAME:-aif-meridian-ai103-2rnjgv}"
LOC="${AZURE_REGION:-eastus2}"

echo "=== 1. Subscription Quotas in ${LOC} (TPM in thousands) ==="
az cognitiveservices usage list --location "$LOC" \
  --query '[?currentValue > `0`].{Quota:name.value, UsedK:currentValue, LimitK:limit}' \
  -o table

echo ""
echo "=== 2. Deployment Capacity & SKU Allocation (${ACC}) ==="
az cognitiveservices account deployment list -g "$RG" -n "$ACC" \
  --query "[].{Deployment:name, SKU:sku.name, CapK_TPM:sku.capacity, State:properties.provisioningState}" \
  -o table

# Reference: Provisioned Throughput (PTU) -> Standard Spillover (prevents 429 on bursts)
# az cognitiveservices account deployment create -g "$RG" -n "$ACC" \
#   --deployment-name gpt-4.1-ptu --model-name gpt-4.1 --model-version 2025-04-14 \
#   --model-format OpenAI --sku-name ProvisionedManaged --sku-capacity 15 \
#   --spillover-deployment-name gpt-4.1

echo ""
echo "=== 3. Apply Workload Cost-Attribution Tags Directly to Foundry Resource ==="
# Note: Azure Resource Group tags do NOT inherit automatically to child resources.
az cognitiveservices account update -g "$RG" -n "$ACC" \
  --tags course=ai-103 project=meridian-fieldops workload=genai-router cost-center=fieldops-ai \
  --query "{Resource:name, Location:location, Tags:tags}" -o json
