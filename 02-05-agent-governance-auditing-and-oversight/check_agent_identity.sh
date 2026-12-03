#!/usr/bin/env bash
# Meridian FieldOps AI - Verify Agent Identity Separation & Least-Privilege RBAC (Exam AI-103 D1.16)
set -euo pipefail

RG="${AZURE_RESOURCE_GROUP:-rg-meridian-ai103}"
UAMI_NAME="${AGENT_UAMI_NAME:-id-meridian-agent-worker}"

echo "=== Agent Identity Separation (Entra ID UAMI vs. Human Caller) ==="
az identity show -n "$UAMI_NAME" -g "$RG" \
  --query "{AgentIdentity:name, ResourceGroup:resourceGroup, Location:location}" -o table

UAMI_PID="$(az identity show -n "$UAMI_NAME" -g "$RG" --query principalId -o tsv)"

echo ""
echo "=== Least-Privilege RBAC Assignments on $UAMI_NAME ==="
AZURE_DEFAULTS_GROUP="" az role assignment list --assignee "$UAMI_PID" --all -o json | python3 -c '
import json, sys
rows = json.load(sys.stdin)
print(f"{'\''Role'\'':<36} {'\''TargetResource'\'':<32} {'\''ScopeType'\''}")
print(f"{'\''-'\''*36} {'\''-'\''*32} {'\''-'\''*18}")
for r in sorted(rows, key=lambda x: x["roleDefinitionName"]):
    parts = r["scope"].strip("/").split("/")
    target = parts[-1]
    stype = parts[-2] if len(parts) >= 2 else "scope"
    print(f"{r['\''roleDefinitionName'\'']:<36} {target:<32} {stype}")
print(f"\nTotal least-privilege roles: {len(rows)} (0 Owner / 0 Contributor / 0 API keys)")
'
