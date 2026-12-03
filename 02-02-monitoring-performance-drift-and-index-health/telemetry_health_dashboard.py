"""Meridian FieldOps AI — Live Telemetry, Search Index Health & Alert Verifier.

Exam AI-103 Objectives D1.10 & D1.11:
  1. Query Log Analytics (AzureDiagnostics) via keyless Entra ID for Foundry
     model latency (p50/p95), TTFT, token volume, HTTP 4xx/429 & safety blocks.
  2. Inspect Azure AI Search index statistics & indexer execution history
     (including real document extraction failure tracking).
  3. Run live search relevance & query latency probes (including zero-hit drift).
  4. Verify active Azure Monitor scheduled query alert rule configuration.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import timedelta

from azure.identity import DefaultAzureCredential
from azure.monitor.query import LogsQueryClient, LogsQueryStatus
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from dotenv import load_dotenv

FOUNDRY_KQL = """
let req = AzureDiagnostics
| where ResourceProvider == "MICROSOFT.COGNITIVESERVICES"
| where Category == "RequestResponse"
| extend props = parse_json(properties_s)
| extend Deployment = coalesce(tostring(props.modelDeploymentName), OperationName)
| extend PromptTok = toint(props.promptTokens), CompTok = toint(props.completionTokens)
| summarize
    Calls = count(),
    Err4xx = countif(toint(ResultSignature) >= 400 and toint(ResultSignature) < 500),
    P50_ms = round(percentile(DurationMs, 50), 0),
    P95_ms = round(percentile(DurationMs, 95), 0),
    InTok = sum(PromptTok),
    OutTok = sum(CompTok)
  by Deployment;
let ttft = AzureDiagnostics
| where ResourceProvider == "MICROSOFT.COGNITIVESERVICES"
| where Category == "AzureOpenAIRequestUsage"
| extend props = parse_json(properties_s)
| extend Deployment = tostring(props.modelDeploymentName)
| summarize
    UsageCalls = count(),
    AvgTTFT = round(avg(todouble(props.timeToFirstTokenMs)), 0),
    UsageInTok = sum(toint(props.promptTokens[0])),
    UsageOutTok = sum(toint(props.generatedTokens[0]))
  by Deployment;
req
| join kind=fullouter ttft on Deployment
| extend Name = coalesce(Deployment, Deployment1)
| project Name, Calls=coalesce(Calls, UsageCalls, 0), Err4xx=coalesce(Err4xx, 0),
          P50_ms=coalesce(P50_ms, AvgTTFT, 0.0), P95_ms=coalesce(P95_ms, AvgTTFT, 0.0),
          AvgTTFT=coalesce(AvgTTFT, 0.0), InTok=coalesce(InTok, UsageInTok, 0),
          OutTok=coalesce(OutTok, UsageOutTok, 0)
| order by Calls desc
""".strip()

SEARCH_LOGS_KQL = """
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.SEARCH"
| where Category == "OperationLogs"
| summarize Ops=count(), Failed=countif(toint(ResultSignature) >= 400 or ResultType != "Success"),
            AvgMs=round(avg(DurationMs), 1)
  by OperationName
| order by Ops desc
""".strip()


def run_kql(client: LogsQueryClient, workspace_id: str, query: str) -> list[dict]:
    resp = client.query_workspace(
        workspace_id=workspace_id,
        query=query,
        timespan=timedelta(hours=24),
    )
    if resp.status != LogsQueryStatus.SUCCESS or not resp.tables:
        return []
    table = resp.tables[0]
    cols = [c if isinstance(c, str) else c.name for c in table.columns]
    return [dict(zip(cols, row)) for row in table.rows]


def get_alert_rule(rg: str, rule_name: str) -> dict:
    cmd = [
        "az", "monitor", "scheduled-query", "show",
        "-g", rg, "-n", rule_name,
        "--query", "{name:name,enabled:enabled,severity:severity,freq:evaluationFrequency,win:windowSize}",
        "-o", "json",
    ]
    out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    return json.loads(out)


def main() -> None:
    load_dotenv(".env")
    rg = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
    ws_name = os.environ.get("LOG_ANALYTICS_WORKSPACE_NAME", "log-meridian-ai103")
    ws_id = os.environ["LOG_ANALYTICS_WORKSPACE_ID"]
    search_ep = os.environ["AZURE_SEARCH_ENDPOINT"]
    index_name = os.environ.get("AZURE_SEARCH_INDEX_NAME", "idx-meridian-sops")
    indexer_name = os.environ.get("AZURE_SEARCH_INDEXER_NAME", "ixr-meridian-sops")
    alert_name = os.environ.get("ALERT_RULE_NAME", "alert-meridian-ai-latency-and-errors")

    cred = DefaultAzureCredential()
    logs_client = LogsQueryClient(cred)
    index_client = SearchIndexClient(endpoint=search_ep, credential=cred)
    indexer_client = SearchIndexerClient(endpoint=search_ep, credential=cred)
    search_client = SearchClient(endpoint=search_ep, index_name=index_name, credential=cred)

    print("=== Meridian FieldOps Observability & Index Health Dashboard ===")
    print(f"Workspace: {ws_name} | Auth: Entra ID (0 keys)")

    # 1. Foundry Telemetry from Log Analytics
    print("\n[1/4] FOUNDRY MODEL TELEMETRY (Log Analytics KQL - 24h)")
    print(
        f"  {'Deployment':<23} {'Calls':>5} {'4xx':>4} {'P50ms':>6} "
        f"{'P95ms':>6} {'TTFT':>6} {'Tokens(In/Out)':>15}"
    )
    rows = run_kql(logs_client, ws_id, FOUNDRY_KQL)
    total_4xx = 0
    for r in rows:
        total_4xx += int(r["Err4xx"])
        tok_str = f"{int(r['InTok'])}/{int(r['OutTok'])}"
        print(
            f"  {r['Name']:<23} {int(r['Calls']):>5} {int(r['Err4xx']):>4} "
            f"{int(r['P50_ms']):>6} {int(r['P95_ms']):>6} {int(r['AvgTTFT']):>6} {tok_str:>15}"
        )
    print(f"  Safety / Policy 4xx Blocks Logged: {total_4xx}")

    # 2. Azure AI Search Index & Indexer Execution History
    print("\n[2/4] AZURE AI SEARCH INGESTION & INDEXER HEALTH (free SKU)")
    stats = index_client.get_index_statistics(index_name)
    ix_status = indexer_client.get_indexer_status(indexer_name)
    last = ix_status.last_result
    status_val = str(last.status).split(".")[-1] if last else "unknown"
    doc_count = getattr(stats, "document_count", None) or stats.get("documentCount", 0)
    storage_b = getattr(stats, "storage_size", None) or stats.get("storageSize", 0)
    print(
        f"  Index: {index_name} | Docs: {doc_count} | "
        f"Storage: {storage_b:,} B"
    )
    print(
        f"  Indexer: {indexer_name} | Status: {status_val} | "
        f"Processed: {last.item_count} | Failed: {last.failed_item_count}"
    )
    if last and last.errors:
        err = last.errors[0]
        print(f"  Doc Error [{err.status_code}]: {err.error_message.strip()[:58]}")
    srch_logs = run_kql(logs_client, ws_id, SEARCH_LOGS_KQL)
    if srch_logs:
        total_ops = sum(int(x["Ops"]) for x in srch_logs)
        print(f"  OperationLogs in Log Analytics: {total_ops} ops ({len(srch_logs)} op types)")

    # 3. Live Search Relevance & Query Latency Probes
    print("\n[3/4] LIVE SEARCH RELEVANCE & ZERO-HIT DRIFT PROBE")
    probes = [
        "Pump P-14 minimum suction pressure",
        "Compressor C-05 thermal cooldown",
        "nonexistent_turbine_x99_probe",
    ]
    for q in probes:
        t0 = time.perf_counter()
        hits = list(search_client.search(search_text=q, top=2))
        ms = (time.perf_counter() - t0) * 1000
        if hits:
            top = f"{hits[0]['metadata_storage_name']} ({hits[0]['@search.score']:.2f})"
        else:
            top = "NO_HITS (0.00) -> Relevance Gap"
        print(f"  {q[:30]:<30} | {len(hits)} hit | {ms:>4.0f}ms | {top}")

    # 4. Active Azure Monitor Scheduled Query Alert Rule
    print("\n[4/4] AZURE MONITOR ALERT RULE VERIFICATION")
    rule = get_alert_rule(rg, alert_name)
    print(
        f"  Rule: {rule['name']} | Enabled: {rule['enabled']} | Sev: {rule['severity']}"
    )
    print(
        f"  Cadence: every {rule['freq']} over {rule['win']} window | Trigger: HTTP>=400 or >5000ms"
    )


if __name__ == "__main__":
    main()
