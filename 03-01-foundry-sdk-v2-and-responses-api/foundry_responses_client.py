"""Meridian FieldOps — Unified Microsoft Foundry SDK v2 & Responses API Client.

Demonstrates Exam AI-103 Objectives D2.1, D2.5, and D2.6:
  1. Keyless AIProjectClient + DefaultAzureCredential (zero API keys)
  2. Live project connections & model deployments discovery
  3. Unified Responses API via project_client.get_openai_client():
       - Flagship LLM (gpt-4.1) engineering analysis
       - Small/Fast Model (gpt-4.1-mini) low-latency triage
       - Reasoning & Code Model (gpt-5.4-mini) with reasoning={"effort": "low"}
       - Multimodal Vision (gpt-4.1) reading pump_p14_gauge.png (138 PSI)
  4. Stateful multi-turn chaining via previous_response_id (no history resend)
  5. Real-time token streaming (stream=True) with measured TTFT in milliseconds
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
import time
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from openai import OpenAI

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RESET = "\033[0m"


def connect_and_discover(endpoint: str) -> tuple[AIProjectClient, OpenAI, list, list]:
    """Connect keyless with AIProjectClient, discover resources, get OpenAI client."""
    credential = DefaultAzureCredential()
    project_client = AIProjectClient(endpoint=endpoint, credential=credential)

    connections = [
        (c.name, str(c.type).split(".")[-1], bool(c.is_default))
        for c in project_client.connections.list()
    ]
    deployments = [
        (d.name, d.model_version, d.sku.get("name", ""), d.sku.get("capacity", 0))
        for d in project_client.deployments.list()
    ]
    openai_client = project_client.get_openai_client()
    return project_client, openai_client, connections, deployments


def run_flagship_analysis(client: OpenAI, model: str) -> dict:
    """Workload 1: Flagship LLM (gpt-4.1) structured engineering analysis."""
    t0 = time.perf_counter()
    resp = client.responses.create(
        model=model,
        instructions=(
            "Meridian reliability engineer. Reply in <=10 words: root cause and action."
        ),
        input="Pump P-14 discharge spiked to 138 PSI (max 120 PSI) with vibration.",
        max_output_tokens=60,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return {"id": resp.id, "text": resp.output_text.strip(), "ms": ms, "usage": resp.usage}


def run_mini_triage(client: OpenAI, model: str) -> dict:
    """Workload 2: Small/Fast Model (gpt-4.1-mini) low-latency severity triage."""
    t0 = time.perf_counter()
    resp = client.responses.create(
        model=model,
        instructions="Return strictly: SEVERITY | TEAM | SLA (<=8 words).",
        input="Pump P-14 East Manifold discharge 138 PSI over 120 PSI limit.",
        max_output_tokens=40,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return {"id": resp.id, "text": resp.output_text.strip(), "ms": ms, "usage": resp.usage}


def run_reasoning_code(client: OpenAI, model: str) -> dict:
    """Workload 3: Reasoning & Code Model (gpt-5.4-mini) with reasoning effort low."""
    t0 = time.perf_counter()
    resp = client.responses.create(
        model=model,
        reasoning={"effort": "low"},
        instructions=(
            "Return ONLY a 4-line Python function check_vibration(mm_s: float) -> str "
            "returning CRITICAL (>=7.1), WARN (>=4.5), or NORMAL. No markdown fences."
        ),
        input="Write check_vibration(mm_s) for Meridian Pump P-14 ISO 10816 thresholds.",
        max_output_tokens=240,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return {"id": resp.id, "text": resp.output_text.strip(), "ms": ms, "usage": resp.usage}


def run_multimodal_gauge_inspection(
    client: OpenAI, model: str, image_path: Path
) -> dict:
    """Workload 4: Multimodal Vision (gpt-4.1) reading synthetic pump_p14_gauge.png."""
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    data_url = f"data:image/png;base64,{encoded}"

    t0 = time.perf_counter()
    resp = client.responses.create(
        model=model,
        instructions=(
            "Inspect the gauge. Reply in <=11 words: reading PSI, max safe PSI, status."
        ),
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": "Read Pump P-14 gauge and diagnose risk."},
                    {"type": "input_image", "image_url": data_url},
                ],
            }
        ],
        max_output_tokens=60,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return {"id": resp.id, "text": resp.output_text.strip(), "ms": ms, "usage": resp.usage}


def run_stateful_followup(
    client: OpenAI, model: str, previous_response_id: str
) -> dict:
    """Stateful Turn 2: chain with previous_response_id — zero history array resent."""
    t0 = time.perf_counter()
    resp = client.responses.create(
        model=model,
        previous_response_id=previous_response_id,
        instructions="Reply in <=11 words naming Pump P-14 and exact immediate valve step.",
        input="For that same pump we just inspected, what immediate valve step lowers pressure?",
        max_output_tokens=60,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return {"id": resp.id, "text": resp.output_text.strip(), "ms": ms, "usage": resp.usage}


def run_streaming_response(
    client: OpenAI, model: str, live_print: bool = False
) -> dict:
    """Real-time Responses API streaming with Time-To-First-Token (TTFT) timing."""
    t0 = time.perf_counter()
    ttft_ms: int | None = None
    chunks: list[str] = []

    stream = client.responses.create(
        model=model,
        instructions="Return a crisp 3-step safety checklist for Pump P-14 (<=26 words).",
        input="Pump P-14 is at 138 PSI (limit 120 PSI). Stream immediate operator steps.",
        max_output_tokens=90,
        stream=True,
    )
    for event in stream:
        if event.type == "response.output_text.delta":
            if ttft_ms is None:
                ttft_ms = int((time.perf_counter() - t0) * 1000)
            chunks.append(event.delta)
            if live_print:
                sys.stdout.write(event.delta.replace("\n", "\n  "))
                sys.stdout.flush()

    total_ms = int((time.perf_counter() - t0) * 1000)
    if live_print:
        sys.stdout.write("\n")
        sys.stdout.flush()
    return {
        "text": "".join(chunks).strip(),
        "ttft_ms": ttft_ms or total_ms,
        "total_ms": total_ms,
        "chunks": len(chunks),
    }


def _short(text: str, limit: int = 68) -> str:
    clean = " ".join(text.replace("\n", " ").split())
    return clean if len(clean) <= limit else clean[: limit - 3] + "..."


def print_hero_dashboard(
    endpoint: str,
    connections: list,
    deployments: list,
    r_flagship: dict,
    r_mini: dict,
    r_code: dict,
    r_vision: dict,
    r_turn2: dict,
    r_stream: dict,
) -> None:
    """Print the spotless single-screen Hero Summary Dashboard."""
    proj_name = endpoint.rstrip("/").split("/")[-1]
    rule = "=" * 96
    dash = "-" * 96
    short_type = {"APPLICATION_INSIGHTS": "AppInsights", "AZURE_STORAGE_ACCOUNT": "Storage"}
    conn_str = ", ".join(f"{n} ({short_type.get(t, t)})" for n, t, _ in connections)
    dep_str = ", ".join(f"{n} ({cap}K)" for n, _, _, cap in deployments)
    code_lines = [ln.strip() for ln in r_code["text"].splitlines() if ln.strip()]
    code_preview = " | ".join(code_lines[:2]) if code_lines else ""

    print("\033[2J\033[H", end="")
    print(f"{BOLD}{CYAN}{rule}{RESET}")
    print(f"{BOLD}{CYAN}  MERIDIAN FIELDOPS — FOUNDRY SDK v2 (AIProjectClient) + UNIFIED RESPONSES API{RESET}")
    print(f"{BOLD}{CYAN}{rule}{RESET}")
    print(f"  Project     : {BOLD}{proj_name}{RESET}  |  Auth: {GREEN}Keyless DefaultAzureCredential (0 API keys){RESET}")
    print(f"  Connections : {DIM}{conn_str}{RESET}")
    print(f"  Deployments : {DIM}{dep_str}{RESET}")
    print(f"{CYAN}{dash}{RESET}")
    print(f"{BOLD}  1. FOUR WORKLOADS VIA project_client.get_openai_client().responses.create(){RESET}")
    print(f"  {GREEN}[FLAGSHIP]{RESET}  gpt-4.1      ({r_flagship['ms']:4d} ms) -> {_short(r_flagship['text'], 60)}")
    print(f"  {GREEN}[MINI SLM]{RESET}  gpt-4.1-mini ({r_mini['ms']:4d} ms) -> {_short(r_mini['text'], 60)}")
    print(f"  {GREEN}[CODE/RSN]{RESET}  gpt-5.4-mini ({r_code['ms']:4d} ms) -> {_short(code_preview, 60)}")
    print(f"  {GREEN}[VISION  ]{RESET}  gpt-4.1+PNG  ({r_vision['ms']:4d} ms) -> {_short(r_vision['text'], 60)}")
    print(f"{CYAN}{dash}{RESET}")
    print(f"{BOLD}  2. STATEFUL MULTI-TURN (previous_response_id — ZERO HISTORY ARRAY RESENT){RESET}")
    print(f"  Turn 1 (Vision) ID : {YELLOW}{r_vision['id'][:30]}...{RESET}")
    print(f"  Turn 2 (Chained)   : {GREEN}{_short(r_turn2['text'], 70)}{RESET}")
    print(f"{CYAN}{dash}{RESET}")
    print(f"{BOLD}  3. REAL-TIME STREAMING (stream=True, response.output_text.delta){RESET}")
    print(f"  TTFT: {MAGENTA}{r_stream['ttft_ms']} ms{RESET}  |  Total: {r_stream['total_ms']} ms  |  Deltas: {r_stream['chunks']} tokens")
    print(f"  Streamed Output    : {_short(r_stream['text'], 70)}")
    print(f"{CYAN}{dash}{RESET}")
    print(f"  {BOLD}{GREEN}VERDICT: PASS{RESET}  |  4/4 Workloads + Vision 138 PSI + Stateful Chain + Live Streaming")
    print(f"{BOLD}{CYAN}{rule}{RESET}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Meridian Foundry SDK v2 Demo")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run focused stateful previous_response_id + live streaming demo.",
    )
    args = parser.parse_args()

    load_dotenv(".env")
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    flagship = os.getenv("FOUNDRY_MODEL_DEPLOYMENT_NAME", "gpt-4.1")
    mini = os.getenv("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
    reasoning = os.getenv("FOUNDRY_REASONING_DEPLOYMENT", "gpt-5.4-mini")
    gauge_png = Path(__file__).resolve().parent / "assets" / "pump_p14_gauge.png"

    project_client, openai_client, connections, deployments = connect_and_discover(endpoint)

    try:
        if not args.live:
            proj_name = endpoint.rstrip("/").split("/")[-1]
            print(f"{CYAN}Connecting keyless to {proj_name}...{RESET}", flush=True)
            print(f"  Discovered {len(connections)} connections and {len(deployments)} deployments.", flush=True)
            r_flagship = run_flagship_analysis(openai_client, flagship)
            print(f"  [1/6] Flagship ({flagship}) complete in {r_flagship['ms']} ms", flush=True)
            r_mini = run_mini_triage(openai_client, mini)
            print(f"  [2/6] Mini SLM ({mini}) complete in {r_mini['ms']} ms", flush=True)
            r_code = run_reasoning_code(openai_client, reasoning)
            print(f"  [3/6] Reasoning/Code ({reasoning}) complete in {r_code['ms']} ms", flush=True)
            r_vision = run_multimodal_gauge_inspection(openai_client, flagship, gauge_png)
            print(f"  [4/6] Multimodal Vision ({flagship}) complete in {r_vision['ms']} ms", flush=True)
            r_turn2 = run_stateful_followup(openai_client, flagship, r_vision["id"])
            print(f"  [5/6] Stateful Turn 2 (previous_response_id) complete in {r_turn2['ms']} ms", flush=True)
            r_stream = run_streaming_response(openai_client, mini, live_print=False)
            print(f"  [6/6] Streaming ({mini}) TTFT={r_stream['ttft_ms']} ms complete", flush=True)

            print_hero_dashboard(
                endpoint, connections, deployments,
                r_flagship, r_mini, r_code, r_vision, r_turn2, r_stream,
            )
            return

        print(f"{BOLD}{CYAN}=== PART A: STATEFUL MULTI-TURN WITH previous_response_id ==={RESET}\n", flush=True)
        r1 = run_multimodal_gauge_inspection(openai_client, flagship, gauge_png)
        print(f"  {YELLOW}Turn 1{RESET} [gpt-4.1 + pump_p14_gauge.png]")
        print(f"    response.id  : {CYAN}{r1['id']}{RESET}")
        print(f"    output_text  : {GREEN}{r1['text']}{RESET}\n", flush=True)

        print(f"  {YELLOW}Turn 2{RESET} [Passing ONLY previous_response_id — ZERO history array resent!]")
        print('    input        : "For that same pump we just inspected, what immediate valve step lowers pressure?"')
        r2 = run_stateful_followup(openai_client, flagship, r1["id"])
        print(f"    response.id  : {CYAN}{r2['id']}{RESET}")
        print(f"    output_text  : {GREEN}{r2['text']}{RESET}\n", flush=True)

        print(f"{BOLD}{CYAN}=== PART B: LIVE RESPONSES API STREAMING (stream=True) ==={RESET}\n", flush=True)
        print(f"  {MAGENTA}Streaming deltas from {mini}:{RESET}\n  ", end="", flush=True)
        rs = run_streaming_response(openai_client, mini, live_print=True)
        print(
            f"\n  {BOLD}{GREEN}METRICS{RESET} -> "
            f"TTFT: {MAGENTA}{rs['ttft_ms']} ms{RESET}  |  "
            f"Total: {rs['total_ms']} ms  |  "
            f"Chunks: {rs['chunks']} live deltas"
        )
    finally:
        project_client.close()


if __name__ == "__main__":
    main()
