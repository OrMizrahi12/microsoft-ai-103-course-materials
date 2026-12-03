# Lesson 4.4: Model Context Protocol (MCP) in Microsoft Foundry — Toolboxes & Custom MCP Servers

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objectives Covered:** **D2.9** (Integrate agent tools — MCP servers, APIs, custom functions) & **D1.4** (Choose tool integration services)

## Included Files

- [`mcp_fieldops_server.py`](./mcp_fieldops_server.py) — Custom Python Model Context Protocol (MCP) server built with the official MCP Python SDK v2 (`MCPServer`, renamed from `FastMCP` in v1), `uvicorn`, and Pydantic v2 (`Literal` aliases + `Field(ge=1, le=50)`). Supports both **Streamable HTTP** (`http://127.0.0.1:8765/mcp`) for remote production and Foundry connections and **stdio** for local CLI / VS Code Foundry Toolkit subprocesses. Exposes three strongly typed Meridian FieldOps tools:
  - `get_asset_telemetry(asset_id)` — Returns live pressure, safe limit, vibration, lockout breaker, and alarm status (`AssetTelemetry`).
  - `check_spare_parts_stock(part_sku, warehouse)` — Computes on-hand, reserved, available stock, and unit cost (`SparePartsStock`).
  - `draft_dispatch_order(asset_id, part_sku, quantity, urgency)` — Enforces `Field(ge=1, le=50)` at the MCP protocol boundary and flags orders >= `$1,000` with `requires_human_approval=True` and `status="PENDING_APPROVAL"`.
- [`mcp_agent_lab.py`](./mcp_agent_lab.py) — Keyless Python MCP client and Microsoft Foundry lab harness (`azure-ai-projects`, `azure-identity` `DefaultAzureCredential`, `mcp` `streamable_http_client` + `ClientSession`) that:
  - Starts the local Streamable HTTP MCP server, completes `initialize` -> `tools/list` -> three `tools/call` operations, and proves invalid-argument rejection (`quantity=999` -> `is_error=True`, `Input should be less than or equal to 50`).
  - Registers a reusable Foundry Toolbox (`meridian-mcp-toolbox` via `MCPToolboxTool`) and a keyless Foundry Prompt Agent (`MeridianMCPAgent` via `MCPTool`, `require_approval="never"`) pointing to the hosted Microsoft Learn MCP server (`https://learn.microsoft.com/api/mcp`).
  - Invokes `MeridianMCPAgent` through the Responses API (`agent_reference`) and extracts server-side `mcp_list_tools` + `mcp_call` protocol items and official `learn.microsoft.com` citations.
  - Runs `--mcp-audit` to inspect the live Foundry MCP agent and Toolbox alongside the Exam AI-103 D1.4 / D2.9 comparison matrix (`MCPTool` vs `OpenApiTool` vs `FunctionTool`), transports, auth modes, and approval policies.
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MINI_DEPLOYMENT`, region, and project placeholders; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 Objectives D2.9 & D1.4 study sheet covering MCP protocol flow, transports, Foundry Toolboxes, authentication modes, and `require_approval` governance.

## Quick Start

1. Sign in to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced):
   ```bash
   az login
   ```
2. Install Python dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-projects azure-identity openai mcp uvicorn pydantic python-dotenv
   ```
3. Copy `.env.example` to `.env` and populate `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_MINI_DEPLOYMENT` (`gpt-4.1-mini`).
4. Place `mcp_fieldops_server.py` and `mcp_agent_lab.py` inside `agents/` (or adjust `SERVER_SCRIPT` to match your layout), then run the complete end-to-end lab:
   ```bash
   uv run python agents/mcp_agent_lab.py
   ```
5. Run the Exam AI-103 architecture, Toolbox, auth, and approval audit:
   ```bash
   uv run python agents/mcp_agent_lab.py --mcp-audit
   ```
6. Optionally run the custom MCP server standalone over Streamable HTTP or stdio:
   ```bash
   uv run python agents/mcp_fieldops_server.py --transport streamable-http --host 127.0.0.1 --port 8765
   uv run python agents/mcp_fieldops_server.py --transport stdio
   ```

## Security & RBAC Reminder

Never commit `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User`). Keep `require_approval="never"` only for public or read-only lookups; use `require_approval="always"` or per-tool approval filters whenever an MCP tool mutates production state.
