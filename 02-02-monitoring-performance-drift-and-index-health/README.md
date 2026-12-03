# Lesson 2.2 — Monitoring Model Performance, Drift, Safety Events & Search Index Health

Companion code, KQL queries, sample SOP documents, and exam notes for **Microsoft Exam AI-103** (Section 2, Lesson 2 — Objectives **D1.10** and **D1.11**).

## Files Included
- `setup_diagnostics_and_alerts.sh` — Azure CLI commands to enable Diagnostic Settings on Microsoft Foundry (`RequestResponse`, `Audit`, `Trace`, `AzureOpenAIRequestUsage`, `AllMetrics`) and Azure AI Search (`OperationLogs`, `AllMetrics`), verify a Scheduled Query Alert Rule, and run a unified KQL summary table.
- `setup_search_ingestion.py` — Keyless (`DefaultAzureCredential`) Python setup creating a Managed Identity Blob data source (`ds-meridian-sops`), index (`idx-meridian-sops`), and indexer (`ixr-meridian-sops`) configured with `max_failed_items=-1`.
- `kql_queries.kql` — Five Log Analytics KQL queries covering p50/p95 latency, HTTP 4xx/429 counts, TTFT/token drift via `parse_json(properties_s)`, safety-filter HTTP 400 blocks, Azure AI Search `OperationLogs`, and combined alert conditions.
- `telemetry_health_dashboard.py` — Keyless 4-plane health verifier using `DefaultAzureCredential`, `LogsQueryClient`, `SearchIndexClient`, `SearchIndexerClient`, and `SearchClient` (including live BM25 and zero-hit relevance drift probes).
- `sops/` — Three sample Meridian FieldOps SOP text documents (`sop-pump-p14-cavitation.txt`, `sop-compressor-c05-thermal.txt`, `sop-valve-v09-actuator.txt`).
- `.env.example` — Template environment variables (replace placeholders with your own Azure resource names and workspace ID).
- `notes.md` — Concise Exam AI-103 study reference for Objectives D1.10 and D1.11.

## Prerequisites
1. Python 3.11+ with `uv` (or `pip`) and Azure CLI (`az login`).
2. Python packages: `azure-identity`, `azure-monitor-query`, `azure-search-documents`, `python-dotenv`.
3. Azure RBAC roles on your identity (no API keys required):
   - **Log Analytics Reader** on your Log Analytics workspace
   - **Search Service Contributor** & **Search Index Data Contributor** on your Azure AI Search service
   - **Storage Blob Data Reader** assigned to your Azure AI Search service's System-Assigned Managed Identity on your storage account

## Quick Start
```bash
cp .env.example .env
# Edit .env with your own resource group, workspace ID, and search endpoint

bash setup_diagnostics_and_alerts.sh
uv run python setup_search_ingestion.py
uv run python telemetry_health_dashboard.py
```
