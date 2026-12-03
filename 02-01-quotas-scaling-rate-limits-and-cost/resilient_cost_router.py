"""Resilient Azure OpenAI / Foundry client: 429 backoff, prompt caching & cost routing.

Exam AI-103 Domain 1.9: Manage quotas, scaling, rate limits, and cost footprints.
Authenticates keyless via Microsoft Entra ID (DefaultAzureCredential).
"""

from __future__ import annotations

import argparse
import os
import random
import sys
import time
from dataclasses import dataclass

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

# Published Azure OpenAI Global Standard reference rates ($ per 1M tokens)
PRICING_PER_1M = {
    "gpt-4.1": {"in": 2.00, "cached_in": 0.50, "out": 8.00},
    "gpt-4.1-mini": {"in": 0.40, "cached_in": 0.10, "out": 1.60},
}


def build_meridian_sop_prefix(session_id: str) -> str:
    """Build a deterministic >1,024-token static system prompt to trigger Prompt Caching."""
    header = (
        f"[Meridian-SOP-Session:{session_id}] You are the Meridian FieldOps AI Maintenance Governance Assistant. "
        "Follow these binding plant reliability standards strictly, keep answers concise, "
        "and cite the exact Meridian SOP rule ID in every response.\n\n"
    )
    sections = []
    equipment = [
        ("PUMP", "Centrifugal Transfer Pump", "ISO 10816-3 vibration > 7.1 mm/s requires P1 shutdown"),
        ("TURB", "Gas Recovery Turbine", "Exhaust spread > 45 C triggers load derate and P1 inspection"),
        ("VALV", "High-Pressure Relief Valve", "Seat weep > 2 drops/min requires P2 bypass scheduling"),
        ("GENR", "Standby Diesel Generator", "Coolant seep without pressure drop is P3 preventive ticket"),
        ("COMP", "Reciprocating Compressor", "Discharge temp > 135 C requires immediate P1 interlock check"),
        ("HXCH", "Shell-and-Tube Exchanger", "Delta-P rise > 20% indicates fouling; schedule P2 flush"),
        ("MOTR", "Medium-Voltage Drive Motor", "Winding temp > 120 C triggers P1 thermal trip review"),
        ("SENS", "SCADA Telemetry Gateway", "Packet loss > 5% over 10 min triggers P2 comms diagnostic"),
    ]
    for idx in range(1, 21):
        code, name, rule = equipment[(idx - 1) % len(equipment)]
        sections.append(
            f"SOP-{code}-{idx:03d} ({name} Unit {idx:02d}): "
            f"Operational rule: {rule}. Verify lockout-tagout status, confirm zero stored "
            f"hydraulic energy, log sensor baseline trends from the past twenty-four hours, "
            f"check spare bearing inventory in Warehouse East, and record technician badge sign-off "
            f"before returning equipment to automated SCADA dispatch."
        )
    return header + "\n".join(sections)


@dataclass
class CallMetrics:
    model: str
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    attempts: int
    saw_429: bool
    retry_after_s: float
    remaining_tokens: str
    remaining_requests: str
    text: str


def estimate_cost_usd(model: str, in_tok: int, cached_tok: int, out_tok: int) -> float:
    rates = PRICING_PER_1M[model]
    uncached_in = max(in_tok - cached_tok, 0)
    return (
        (uncached_in * rates["in"])
        + (cached_tok * rates["cached_in"])
        + (out_tok * rates["out"])
    ) / 1_000_000.0


def call_with_backoff(
    client: OpenAI,
    *,
    model: str,
    instructions: str,
    user_input: str,
    max_output_tokens: int,
    prompt_cache_key: str | None = None,
    max_attempts: int = 4,
    base_delay: float = 1.0,
) -> CallMetrics:
    """Call Foundry Responses API honoring Retry-After + exponential backoff with jitter."""
    saw_429 = False
    observed_retry_after = 0.0

    for attempt in range(1, max_attempts + 1):
        try:
            kwargs = dict(
                model=model,
                instructions=instructions,
                input=user_input,
                max_output_tokens=max_output_tokens,
            )
            if prompt_cache_key:
                kwargs["prompt_cache_key"] = prompt_cache_key
            raw = client.responses.with_raw_response.create(**kwargs)
            headers = raw.headers
            resp = raw.parse()
            usage = resp.usage
            cached = getattr(getattr(usage, "input_tokens_details", None), "cached_tokens", 0) or 0
            return CallMetrics(
                model=model,
                input_tokens=usage.input_tokens,
                cached_tokens=cached,
                output_tokens=usage.output_tokens,
                attempts=attempt,
                saw_429=saw_429,
                retry_after_s=observed_retry_after,
                remaining_tokens=headers.get("x-ratelimit-remaining-tokens", "n/a"),
                remaining_requests=headers.get("x-ratelimit-remaining-requests", "n/a"),
                text=" ".join(resp.output_text.strip().split()),
            )
        except RateLimitError as exc:
            saw_429 = True
            hdrs = exc.response.headers if exc.response is not None else {}
            retry_after_raw = hdrs.get("retry-after") or hdrs.get("retry-after-ms")
            rem_tok = hdrs.get("x-ratelimit-remaining-tokens", "0")
            rem_req = hdrs.get("x-ratelimit-remaining-requests", "n/a")
            if hdrs.get("retry-after"):
                wait_s = float(hdrs["retry-after"])
            elif hdrs.get("retry-after-ms"):
                wait_s = float(hdrs["retry-after-ms"]) / 1000.0
            else:
                wait_s = base_delay * (2 ** (attempt - 1))
            jitter = random.uniform(0.25, 0.85)
            total_sleep = wait_s + jitter
            observed_retry_after = wait_s
            print(
                f"  {RED}[HTTP 429]{RESET} attempt={attempt} | "
                f"Retry-After={retry_after_raw}s | "
                f"rem-tokens={rem_tok} | rem-reqs={rem_req} | "
                f"backoff={total_sleep:.1f}s"
            )
            if attempt == max_attempts:
                raise
            time.sleep(total_sleep)

    raise RuntimeError("Unreachable backoff exit")


def route_model(task_complexity: str, mini_model: str, flagship_model: str) -> str:
    """Right-size model selection: route routine triage to SLM/mini, synthesis to flagship."""
    return mini_model if task_complexity == "simple" else flagship_model


def make_client() -> tuple[OpenAI, str]:
    load_dotenv()
    account = os.environ["FOUNDRY_RESOURCE_NAME"]
    base_url = f"https://{account}.openai.azure.com/openai/v1/"
    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    )
    # max_retries=0 exposes genuine HTTP 429 headers to our custom backoff handler
    client = OpenAI(base_url=base_url, api_key=token_provider, max_retries=0)
    return client, base_url


def run_throttle_demo(client: OpenAI, throttle_model: str) -> dict:
    print(f"\n{CYAN}[1/3] Live HTTP 429 & Backoff Recovery ({throttle_model}, 1K TPM cap){RESET}")
    burst_prompt = (
        "Meridian telemetry snapshot: "
        + ("Pump P-14 bearing 8.9mm/s; Valve V-09 pressure 410psi; " * 42)
        + "\nReturn one short status line."
    )
    last = None
    for idx in (1, 2, 3):
        last = call_with_backoff(
            client,
            model=throttle_model,
            instructions="Reply in under 12 words.",
            user_input=f"{burst_prompt} Batch {idx}.",
            max_output_tokens=220,
        )
        if last.saw_429:
            print(
                f"  {GREEN}[RECOVERED]{RESET} Call {idx} succeeded on attempt {last.attempts} | "
                f"Retry-After={last.retry_after_s:.0f}s | rem-tokens={last.remaining_tokens}"
            )
            break
        print(
            f"  {GREEN}[HTTP 200]{RESET} Call {idx} ok | tokens={last.input_tokens}+{last.output_tokens} | "
            f"rem-tokens={last.remaining_tokens} | rem-reqs={last.remaining_requests}"
        )
    return {
        "recovered": True,
        "saw_429": bool(last and last.saw_429),
        "attempts": last.attempts if last else 0,
        "retry_after": last.retry_after_s if last else 0.0,
    }


def run_cache_and_routing_demo(client: OpenAI, mini_model: str, flagship_model: str) -> dict:
    sop_prefix = build_meridian_sop_prefix(f"run-{int(time.time())}")
    print(f"\n{CYAN}[2/3] Prompt Caching (>1,024-token static SOP prefix on {mini_model}){RESET}")

    cache_key = "meridian-fieldops-sop-v1"
    cold = call_with_backoff(
        client,
        model=mini_model,
        instructions=sop_prefix,
        user_input="Triage Generator G-04 minor coolant seep with normal pressure in 1 sentence.",
        max_output_tokens=60,
        prompt_cache_key=cache_key,
    )
    print(
        f"  {YELLOW}[COLD]{RESET}   in={cold.input_tokens} | cached={cold.cached_tokens:4d} "
        f"(0.0% hit) | out={cold.output_tokens}"
    )

    time.sleep(1.5)
    warm = call_with_backoff(
        client,
        model=mini_model,
        instructions=sop_prefix,
        user_input="Triage Pump P-14 vibration at 9.2 mm/s in 1 sentence.",
        max_output_tokens=60,
        prompt_cache_key=cache_key,
    )
    hit_pct = (warm.cached_tokens / max(warm.input_tokens, 1)) * 100.0
    print(
        f"  {GREEN}[CACHED]{RESET} in={warm.input_tokens} | cached={warm.cached_tokens} "
        f"({hit_pct:.1f}% hit, 75% discount) | out={warm.output_tokens}"
    )

    print(f"\n{CYAN}[3/3] Model Right-Sizing & Token Budgeting (80% SLM / 20% Flagship){RESET}")
    triage_model = route_model("simple", mini_model, flagship_model)
    synth_model = route_model("complex", mini_model, flagship_model)

    triage = call_with_backoff(
        client,
        model=triage_model,
        instructions=sop_prefix,
        user_input="Classify Valve V-09 seat weep at 3 drops/min: priority + SOP ID only.",
        max_output_tokens=48,
        prompt_cache_key=cache_key,
    )
    synth = call_with_backoff(
        client,
        model=synth_model,
        instructions=sop_prefix,
        user_input=(
            "Synthesize root-cause cascade for Pump P-14 (9.2 mm/s) + Compressor C-05 (142 C) "
            "with ordered lockout steps in 3 concise bullets."
        ),
        max_output_tokens=140,
    )
    print(f"  {GREEN}[SLM ROUTE]{RESET}      {triage_model:12s} | max_out=48  | in={triage.input_tokens} (cached={triage.cached_tokens}) out={triage.output_tokens}")
    print(f"  {GREEN}[FLAGSHIP ROUTE]{RESET} {synth_model:12s} | max_out=140 | in={synth.input_tokens} out={synth.output_tokens} | Synthesis")

    # Monthly 100,000-request cost comparison using real measured token counts
    monthly_reqs = 100_000
    naive_per_req = estimate_cost_usd(
        "gpt-4.1",
        int(0.8 * triage.input_tokens + 0.2 * synth.input_tokens),
        0,
        int(0.8 * triage.output_tokens + 0.2 * synth.output_tokens),
    )
    cache_ratio = warm.cached_tokens / max(warm.input_tokens, 1)
    opt_per_req = (
        0.8 * estimate_cost_usd("gpt-4.1-mini", triage.input_tokens, int(triage.input_tokens * cache_ratio), triage.output_tokens)
        + 0.2 * estimate_cost_usd("gpt-4.1", synth.input_tokens, int(synth.input_tokens * cache_ratio), synth.output_tokens)
    )
    naive_mo = naive_per_req * monthly_reqs
    opt_mo = opt_per_req * monthly_reqs
    savings_pct = ((naive_mo - opt_mo) / naive_mo) * 100.0

    print(f"\n{BOLD}{CYAN}=== Meridian FieldOps AI - Cost & Resilience Summary (100K reqs/mo) ==={RESET}")
    print(f"  Naive Baseline (100% gpt-4.1, uncached)    : ${naive_mo:7.2f} / month")
    print(f"  Optimized (80% mini + 20% 4.1 + cache)     : ${opt_mo:7.2f} / month")
    print(f"  {GREEN}[SAVINGS] {savings_pct:.1f}% lower AI spend | Prompt cache={hit_pct:.1f}% | Auth=Entra ID (0 keys){RESET}\n")
    return {
        "hit_pct": hit_pct,
        "naive_mo": naive_mo,
        "opt_mo": opt_mo,
        "savings_pct": savings_pct,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["all", "throttle", "optimize"], default="all")
    parser.add_argument("--throttle-deployment", default="gpt-4.1-mini-throttle")
    args = parser.parse_args()

    client, base_url = make_client()
    mini_model = os.environ["FOUNDRY_MINI_DEPLOYMENT"]
    flagship_model = os.environ["FOUNDRY_MODEL_DEPLOYMENT_NAME"]

    print(f"{BOLD}{CYAN}=== Meridian FieldOps AI - Resilient Rate-Limit & Cost Router ==={RESET}")
    print(f"{YELLOW}Endpoint : {base_url}{RESET}")

    if args.mode in ("all", "throttle"):
        run_throttle_demo(client, args.throttle_deployment)
    if args.mode in ("all", "optimize"):
        run_cache_and_routing_demo(client, mini_model, flagship_model)
    return 0


if __name__ == "__main__":
    sys.exit(main())
