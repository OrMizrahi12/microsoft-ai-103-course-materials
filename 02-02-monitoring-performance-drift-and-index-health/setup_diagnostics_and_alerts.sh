#!/usr/bin/env bash
# Meridian FieldOps AI — Diagnostics, Search Provisioning & Alert Setup (Exam AI-103 D1.10 / D1.11)
set -euo pipefail

RG="${AZURE_RESOURCE_GROUP:-rg-meridian-ai103}"
FOUNDRY="${FOUNDRY_RESOURCE_NAME:-aif-meridian-ai103-2rnjgv}"
SEARCH="srch-meridian-ai103-2rnjgv"
LOG_WS="${LOG_ANALYTICS_WORKSPACE_NAME:-log-meridian-ai103}"

FOUNDRY_ID=$(az cognitiveservices account show -g "$RG" -n "$FOUNDRY" --query id -o tsv)
SEARCH_ID=$(az search service show -g "$RG" -n "$SEARCH" --query id -o tsv)
LOG_ID=$(az monitor log-analytics workspace show -g "$RG" -n "$LOG_WS" --query id -o tsv)
WS_GUID=$(az monitor log-analytics workspace show -g "$RG" -n "$LOG_WS" --query customerId -o tsv)

echo "=== 1. Foundry Diagnostic Settings (RequestResponse, Audit, Trace, Usage, AllMetrics) ==="
az monitor diagnostic-settings create \
  --name diag-meridian-foundry \
  --resource "$FOUNDRY_ID" \
  --workspace "$LOG_ID" \
  --logs '[
    {"category":"RequestResponse","enabled":true},
    {"category":"Audit","enabled":true},
    {"category":"Trace","enabled":true},
    {"category":"AzureOpenAIRequestUsage","enabled":true}
  ]' \
  --metrics '[{"category":"AllMetrics","enabled":true}]' \
  --query "{name:name,logs:logs[?enabled].category,metrics:metrics[?enabled].category}" -o json

echo "=== 2. Azure AI Search Diagnostic Settings (OperationLogs, AllMetrics) ==="
az monitor diagnostic-settings create \
  --name diag-meridian-search \
  --resource "$SEARCH_ID" \
  --workspace "$LOG_ID" \
  --logs '[{"category":"OperationLogs","enabled":true}]' \
  --metrics '[{"category":"AllMetrics","enabled":true}]' \
  --query "{name:name,logs:logs[?enabled].category,metrics:metrics[?enabled].category}" -o json

echo "=== 3. Azure Monitor Scheduled Query Alert Rule ==="
az monitor scheduled-query show \
  -g "$RG" -n alert-meridian-ai-latency-and-errors \
  --query "{name:name,enabled:enabled,severity:severity,evalFreq:evaluationFrequency,windowSize:windowSize}" -o json

echo "=== 4. Live KQL Telemetry Summary (Foundry + AI Search) ==="
az monitor log-analytics query -w "$WS_GUID" --timespan PT24H \
  --analytics-query 'AzureDiagnostics | where ResourceProvider in ("MICROSOFT.COGNITIVESERVICES","MICROSOFT.SEARCH") | where OperationName in ("create-response","Query.Search","Indexers.Status","Indexing.Index","embeddings_create") | extend Service=iff(ResourceProvider=="MICROSOFT.SEARCH","AI-Search","Foundry") | summarize Calls=count(), Err4xx=countif(toint(ResultSignature)>=400), AvgMs=round(avg(DurationMs),0), P95Ms=round(percentile(DurationMs,95),0) by Service, Category, OperationName, Status=ResultSignature | order by Calls desc | take 6' \
  -o table
