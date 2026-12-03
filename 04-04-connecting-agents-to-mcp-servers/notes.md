# Study Notes — Lesson 4.4: Model Context Protocol (MCP) & Foundry Toolboxes (Exam AI-103 D2.9 & D1.4)

## 1. Core MCP Protocol Flow
Every MCP client (custom Python `ClientSession`, Microsoft Foundry Agent Service, or VS Code) follows the same JSON-RPC 2.0 contract:
1. **`initialize`** — Negotiates protocol version (for example `2025-11-25`) and exchanges server identity (`meridian-fieldops-mcp`).
2. **`tools/list`** — Dynamically discovers every exposed tool name, description, and Pydantic-generated JSON Schema at runtime (zero hardcoded client manifests).
3. **`tools/call`** — Executes a tool with structured arguments and validates inputs at the protocol boundary; invalid inputs (such as `quantity=999` against `Field(ge=1, le=50)`) return `is_error=True` before business logic runs.

## 2. Exam AI-103 D1.4 & D2.9 Tool Integration Decision Matrix
| Mechanism | Discovery & Schema | Runtime & Best Fit |
|---|---|---|
| **`MCPTool` / MCP** | Dynamic `tools/list` | Standard open protocol, reusable Foundry Toolboxes, multi-agent & IDE sharing |
| **`OpenApiTool`** | Static OpenAPI 3.0 spec | Calling existing REST APIs with zero custom server wrapper |
| **`FunctionTool`** | Local JSON schema | Client-side Python callbacks or local process state |

**Architectural rule:** Choose **`MCPTool` + reusable Foundry Toolboxes (`MCPToolboxTool`)** when multiple Prompt Agents, hosted agents, or developer workflows share evolving domain tools so one versioned MCP server stays the single source of truth.

## 3. Transports: Streamable HTTP vs stdio
- **Streamable HTTP (`HTTP POST /mcp`):** Current standard for remote Microsoft Foundry Agent Service and Foundry Toolboxes (older SSE transport is deprecated after August 2025).
- **`stdio`:** Local subprocess transport for CLI tools and VS Code Foundry Toolkit workflows.

## 4. Python MCP SDK v2 (`MCPServer`)
- MCP Python SDK v2 renamed `FastMCP` (v1) to **`MCPServer`** (`from mcp.server.mcpserver import MCPServer`) while keeping the `@mcp.tool()` decorator pattern.
- Combine Python `Literal[...]` aliases with Pydantic `BaseModel` and `Field(ge=..., le=...)` to enforce strict schema contracts automatically.

## 5. Production Foundry MCP Auth & Approval Policies
- **Foundry MCP Connection Auth Modes:**
  1. **Microsoft Entra ID** (Managed Identity or OAuth identity passthrough) — preferred enterprise keyless auth.
  2. **OAuth 2.0** — delegated third-party or enterprise APIs.
  3. **API Key / Custom Headers** — legacy or header-authenticated MCP servers.
  4. **Unauthenticated** — public read-only documentation servers such as `https://learn.microsoft.com/api/mcp`.
- **Approval Governance (`require_approval`):**
  - `require_approval="never"` — safe for read-only lookups (such as Microsoft Learn docs search).
  - `require_approval="always"` or per-tool approval filters — required for state-mutating or high-value actions (human-in-the-loop approval gates covered in Lesson 4.5).
