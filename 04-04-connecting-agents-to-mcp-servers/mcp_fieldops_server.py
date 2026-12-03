"""Meridian FieldOps - Custom Python MCP Server (Streamable HTTP & stdio).

Covers Exam AI-103 Objectives D2.9 & D1.4:
  - Builds a typed Model Context Protocol (MCP) server using the official
    Python MCP SDK v2 (MCPServer, formerly FastMCP in v1) with Pydantic schemas.
  - Exposes dynamic tool discovery (tools/list) and validated tool execution
    (tools/call) over Streamable HTTP (production/Foundry) or stdio (local IDE).
"""

from __future__ import annotations

import argparse
from typing import Literal

import uvicorn
from mcp.server.mcpserver import MCPServer  # MCP SDK v2 (renamed from FastMCP in v1)
from pydantic import BaseModel, Field

AssetId = Literal["PUMP-P14", "COMP-C02", "VALVE-V09"]
PartSku = Literal["SEAL-KIT-P14", "BEARING-C02", "GASKET-V09"]
WarehouseId = Literal["NORTH-HUB", "SOUTH-DEPOT"]
UrgencyLevel = Literal["P1-CRITICAL", "P2-HIGH", "P3-STANDARD"]


class AssetTelemetry(BaseModel):
    asset_id: AssetId
    pressure_psi: float
    safe_limit_psi: float
    vibration_mm_s: float
    breaker_id: str
    alarm_status: str


class SparePartsStock(BaseModel):
    part_sku: PartSku
    warehouse: WarehouseId
    on_hand: int
    reserved: int
    available: int
    unit_cost_usd: float


class DispatchOrderDraft(BaseModel):
    draft_id: str
    asset_id: AssetId
    part_sku: PartSku
    quantity: int
    urgency: UrgencyLevel
    total_cost_usd: float
    requires_human_approval: bool
    status: str


TELEMETRY_STORE: dict[str, dict] = {
    "PUMP-P14": {"pressure_psi": 138.0, "safe_limit_psi": 120.0, "vibration_mm_s": 4.9, "breaker_id": "MCC-4B", "alarm_status": "P1-OVERPRESSURE"},
    "COMP-C02": {"pressure_psi": 92.5, "safe_limit_psi": 115.0, "vibration_mm_s": 2.1, "breaker_id": "MCC-2A", "alarm_status": "NOMINAL"},
    "VALVE-V09": {"pressure_psi": 104.0, "safe_limit_psi": 110.0, "vibration_mm_s": 1.4, "breaker_id": "MCC-7C", "alarm_status": "NOMINAL"},
}

INVENTORY_STORE: dict[tuple[str, str], dict] = {
    ("SEAL-KIT-P14", "NORTH-HUB"): {"on_hand": 6, "reserved": 2, "unit_cost_usd": 740.0},
    ("SEAL-KIT-P14", "SOUTH-DEPOT"): {"on_hand": 3, "reserved": 1, "unit_cost_usd": 740.0},
    ("BEARING-C02", "NORTH-HUB"): {"on_hand": 10, "reserved": 3, "unit_cost_usd": 310.0},
    ("GASKET-V09", "NORTH-HUB"): {"on_hand": 24, "reserved": 4, "unit_cost_usd": 95.0},
}

# ---------------------------------------------------------------------------
# MCP Server & Decorated Tools (Auto-Generates JSON Schemas for tools/list)
# ---------------------------------------------------------------------------

mcp = MCPServer(
    name="meridian-fieldops-mcp",
    instructions="Meridian FieldOps telemetry, spare-parts inventory, and dispatch tools.",
)


@mcp.tool()
def get_asset_telemetry(asset_id: AssetId) -> AssetTelemetry:
    """Return live pressure, vibration, lockout breaker, and alarm status for an asset."""
    return AssetTelemetry(asset_id=asset_id, **TELEMETRY_STORE[asset_id])


@mcp.tool()
def check_spare_parts_stock(
    part_sku: PartSku,
    warehouse: WarehouseId = "NORTH-HUB",
) -> SparePartsStock:
    """Check available spare-parts inventory and unit cost at a Meridian warehouse."""
    row = INVENTORY_STORE.get((part_sku, warehouse), {"on_hand": 0, "reserved": 0, "unit_cost_usd": 0.0})
    return SparePartsStock(
        part_sku=part_sku,
        warehouse=warehouse,
        on_hand=row["on_hand"],
        reserved=row["reserved"],
        available=max(0, row["on_hand"] - row["reserved"]),
        unit_cost_usd=row["unit_cost_usd"],
    )


@mcp.tool()
def draft_dispatch_order(
    asset_id: AssetId,
    part_sku: PartSku,
    quantity: int = Field(ge=1, le=50, description="Units to dispatch (1 to 50 max)."),
    urgency: UrgencyLevel = "P1-CRITICAL",
) -> DispatchOrderDraft:
    """Draft a spare-parts dispatch order; orders >= $1,000 require human approval."""
    unit_cost = INVENTORY_STORE.get((part_sku, "NORTH-HUB"), {"unit_cost_usd": 740.0})["unit_cost_usd"]
    total_cost = round(quantity * unit_cost, 2)
    needs_hitl = total_cost >= 1000.0
    return DispatchOrderDraft(
        draft_id="DSP-2026-0414", asset_id=asset_id, part_sku=part_sku,
        quantity=quantity, urgency=urgency, total_cost_usd=total_cost,
        requires_human_approval=needs_hitl,
        status="PENDING_APPROVAL" if needs_hitl else "AUTO_APPROVED",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Meridian FieldOps Custom MCP Server")
    parser.add_argument("--transport", choices=["streamable-http", "stdio"], default="streamable-http")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        app = mcp.streamable_http_app(host=args.host, streamable_http_path="/mcp")
        uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
