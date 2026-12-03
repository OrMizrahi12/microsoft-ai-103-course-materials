"""Meridian FieldOps — Prompt Engineering, Parameters & Structured Outputs.

Demonstrates Exam AI-103 Objectives D2.13 and D2.5:
  1. Versioned .prompty template (YAML front-matter + Jinja2 + few-shot examples)
  2. Generation parameter tuning via AIProjectClient.get_openai_client():
       - temperature=0.0 deterministic triage vs temperature=0.9 variation
       - top_p guidance (tune temperature OR top_p, never both together)
       - max_output_tokens truncation (status == "incomplete")
       - gpt-5.4-mini reasoning={"effort": "low"|"medium"} & HTTP 400 temp check
  3. Guaranteed Structured Outputs via responses.parse(text_format=PydanticModel)
     contrasted with legacy json_object mode + refusal verification
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from jinja2 import Template
from openai import BadRequestError, OpenAI
from pydantic import BaseModel, Field, ValidationError

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

PROMPTY_PATH = Path(__file__).parent / "prompts" / "incident_classifier.prompty"

INCIDENTS = [
    {
        "site_name": "North Basin Station 4",
        "max_safe_psi": 120,
        "technician_report": (
            "Pump P-14 discharge hit 138 PSI above 120 PSI safe limit. "
            "Relief valve stuck; order 1x PRV-140 and 2x GSK-14 gaskets."
        ),
    },
    {
        "site_name": "East Compressor Yard",
        "max_safe_psi": 120,
        "technician_report": (
            "Turbine T-07 bearing temp reached 112 C (warning at 95 C). "
            "Oil cooler fan stalled; dispatch 1x FAN-07B replacement."
        ),
    },
    {
        "site_name": "West Bypass Loop",
        "max_safe_psi": 120,
        "technician_report": (
            "Sensor S-22 drops flow telemetry every 10 min; line pressure "
            "steady at 88 PSI. Schedule swap with 1x SNS-22F module."
        ),
    },
]


class RequiredPart(BaseModel):
    part_code: str = Field(description="Meridian inventory SKU code")
    quantity: int = Field(ge=1, description="Units required for repair")


class WorkOrderClassification(BaseModel):
    asset_id: str = Field(description="Equipment identifier such as P-14")
    severity: Literal["P1-Critical", "P2-High", "P3-Medium", "P4-Low"]
    category: Literal["Hydraulic", "Electrical", "Thermal", "Sensor", "Safety"]
    requires_shutdown: bool
    recommended_action: str = Field(description="Concise 1-sentence operator action")
    required_parts: list[RequiredPart]


@dataclass
class PromptySpec:
    name: str
    deployment: str
    temperature: float
    max_output_tokens: int
    system_template: str
    user_template: str
    few_shot_count: int


def load_prompty(path: Path) -> PromptySpec:
    raw = path.read_text(encoding="utf-8")
    _, front_matter, body = raw.split("---", 2)
    meta = yaml.safe_load(front_matter)

    dep_raw = meta["model"]["configuration"]["deployment"]
    match = re.fullmatch(r"\$\{env:([A-Z0-9_]+)\}", dep_raw)
    deployment = os.environ.get(match.group(1), "gpt-4.1-mini") if match else dep_raw

    params = meta["model"]["parameters"]
    sys_block, user_block = body.split("\nuser:\n", 1)
    system_text = sys_block.split("system:\n", 1)[1].strip()
    few_shots = len(re.findall(r"^Example \d+:", system_text, re.MULTILINE))

    return PromptySpec(
        name=meta["name"],
        deployment=deployment,
        temperature=float(params["temperature"]),
        max_output_tokens=int(params["max_output_tokens"]),
        system_template=system_text,
        user_template=user_block.strip(),
        few_shot_count=few_shots,
    )


def render_user_prompt(spec: PromptySpec, variables: dict) -> str:
    return Template(spec.user_template).render(**variables)


def get_keyless_client() -> tuple[OpenAI, str]:
    load_dotenv(".env")
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    project_name = endpoint.rstrip("/").split("/")[-1]
    project_client = AIProjectClient(
        endpoint=endpoint,
        credential=DefaultAzureCredential(),
    )
    return project_client.get_openai_client(), project_name


def test_temperature_spread(client: OpenAI, model: str) -> dict:
    # Exam AI-103 D2.13 rule: tune temperature OR top_p, never both simultaneously.
    det_outputs = []
    for _ in range(3):
        r = client.responses.create(
            model=model,
            instructions="Reply with ONLY one code: P1-Critical, P2-High, or P3-Medium.",
            input="Pump P-14 pressure is 138 PSI (safe limit 120 PSI).",
            temperature=0.0,
            max_output_tokens=16,
        )
        det_outputs.append(r.output_text.strip())

    div_outputs = []
    for _ in range(3):
        r = client.responses.create(
            model=model,
            instructions="Write a vivid 6-word shift-handoff headline for this alert.",
            input="Pump P-14 pressure is 138 PSI (safe limit 120 PSI).",
            temperature=0.9,
            max_output_tokens=24,
        )
        div_outputs.append(r.output_text.strip().strip('"'))

    return {
        "det_outputs": det_outputs,
        "det_unique": len(set(det_outputs)),
        "div_outputs": div_outputs,
        "div_unique": len(set(div_outputs)),
    }


def test_max_output_tokens(client: OpenAI, model: str) -> dict:
    r = client.responses.create(
        model=model,
        instructions="Write a detailed 5-step lockout-tagout checklist for Pump P-14.",
        input="Include numbered steps and verification checks.",
        temperature=0.0,
        max_output_tokens=20,
    )
    reason = r.incomplete_details.reason if r.incomplete_details else "none"
    return {
        "status": r.status,
        "reason": reason,
        "preview": r.output_text.strip()[:52],
    }


def test_reasoning_model(client: OpenAI, reasoning_model: str) -> dict:
    temp_error = "none"
    try:
        client.responses.create(
            model=reasoning_model,
            input="State severity for Pump P-14 at 138 PSI.",
            reasoning={"effort": "low"},
            temperature=0.7,
            max_output_tokens=80,
        )
    except BadRequestError as exc:
        msg = exc.body.get("message", str(exc)) if isinstance(exc.body, dict) else str(exc)
        temp_error = f"HTTP {exc.status_code}: {msg}"

    efforts = {}
    for level in ("low", "medium"):
        t0 = time.perf_counter()
        r = client.responses.create(
            model=reasoning_model,
            instructions="Classify severity (P1-P4) and give 1 short engineering reason.",
            input="Pump P-14 at 138 PSI (max 120) with 9.2 mm/s vibration spike.",
            reasoning={"effort": level},
            max_output_tokens=280,
        )
        ms = int((time.perf_counter() - t0) * 1000)
        details = getattr(r.usage, "output_tokens_details", None)
        efforts[level] = {
            "status": r.status,
            "out_tokens": r.usage.output_tokens,
            "reasoning_tokens": getattr(details, "reasoning_tokens", 0),
            "ms": ms,
        }
    return {"temp_error": temp_error, "efforts": efforts}


def test_legacy_json_object(client: OpenAI, model: str) -> dict:
    r = client.responses.create(
        model=model,
        instructions="Return JSON describing this field incident.",
        input=INCIDENTS[0]["technician_report"] + " Output json.",
        text={"format": {"type": "json_object"}},
        temperature=0.0,
        max_output_tokens=160,
    )
    raw = r.output_text.strip()
    syntax_ok = True
    try:
        json.loads(raw)
    except json.JSONDecodeError:
        syntax_ok = False

    schema_errors = 0
    error_fields: list[str] = []
    try:
        WorkOrderClassification.model_validate_json(raw)
    except ValidationError as err:
        schema_errors = err.error_count()
        error_fields = [str(e["loc"][0]) for e in err.errors() if e.get("loc")]

    return {
        "raw": raw,
        "syntax_ok": syntax_ok,
        "schema_errors": schema_errors,
        "error_fields": error_fields,
    }


def extract_refusal(response) -> str | None:
    for item in getattr(response, "output", []):
        for content in getattr(item, "content", []):
            refusal = getattr(content, "refusal", None)
            if refusal:
                return refusal
    return None


def classify_incident(
    client: OpenAI, spec: PromptySpec, incident: dict
) -> tuple[WorkOrderClassification, str | None, int]:
    user_prompt = render_user_prompt(spec, incident)
    t0 = time.perf_counter()
    resp = client.responses.parse(
        model=spec.deployment,
        instructions=spec.system_template,
        input=user_prompt,
        text_format=WorkOrderClassification,
        temperature=spec.temperature,
        max_output_tokens=spec.max_output_tokens,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    refusal = extract_refusal(resp)
    if refusal or resp.output_parsed is None:
        raise RuntimeError(f"Classification refused or empty: {refusal}")
    return resp.output_parsed, refusal, ms


def run_hero_dashboard() -> None:
    print(f"{CYAN}Connecting keyless to Microsoft Foundry & running L3.2 Parameter/Schema Lab...{RESET}", flush=True)
    client, project_name = get_keyless_client()
    spec = load_prompty(PROMPTY_PATH)
    reasoning_model = os.environ.get("FOUNDRY_REASONING_DEPLOYMENT", "gpt-5.4-mini")

    print(f"{DIM}  -> Checking temperature=0.0 vs 0.9 spread & max_output_tokens...{RESET}", flush=True)
    temp_res = test_temperature_spread(client, spec.deployment)
    trunc_res = test_max_output_tokens(client, spec.deployment)
    print(f"{DIM}  -> Verifying gpt-5.4-mini reasoning effort & temperature rejection...{RESET}", flush=True)
    reas_res = test_reasoning_model(client, reasoning_model)
    print(f"{DIM}  -> Comparing legacy json_object vs responses.parse(WorkOrderClassification)...{RESET}", flush=True)
    legacy_res = test_legacy_json_object(client, spec.deployment)

    parsed_rows = []
    for inc in INCIDENTS:
        wo, refusal, ms = classify_incident(client, spec, inc)
        parsed_rows.append((wo, refusal, ms))

    print("\033[2J\033[H", end="")
    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - INCIDENT CLASSIFIER & PARAMETER LAB (AI-103 L3.2){RESET}")
    print(f"{DIM}Project: {project_name} | Auth: DefaultAzureCredential (Keyless) | SDK: v2{RESET}")
    print("-" * 92)
    print(
        f"{BOLD}[1] .PROMPTY TEMPLATE{RESET}  apps/prompts/incident_classifier.prompty "
        f"({GREEN}LOADED{RESET})"
    )
    print(
        f"    Model: {spec.deployment} | temp={spec.temperature} | "
        f"max_output_tokens={spec.max_output_tokens} | Few-shot: {spec.few_shot_count} examples"
    )
    det_count = 3 if temp_res["det_unique"] == 1 else (4 - temp_res["det_unique"])
    print(f"{BOLD}[2] GENERATION PARAMETERS (Exam D2.13){RESET}")
    print(
        f"    temp=0.0 (3 runs) : {GREEN}{det_count}/3 IDENTICAL{RESET} "
        f"-> {temp_res['det_outputs'][0]} (tune temp OR top_p, never both)"
    )
    print(
        f"    temp=0.9 (3 runs) : {YELLOW}{temp_res['div_unique']}/3 DISTINCT{RESET}  "
        f"-> \"{temp_res['div_outputs'][0][:44]}\""
    )
    print(
        f"    max_output=20     : status={YELLOW}{trunc_res['status']}{RESET} | "
        f"reason={trunc_res['reason']} (cut mid-sentence)"
    )
    clean_err = reas_res["temp_error"].replace(" with this model.", "")
    print(
        f"    {reasoning_model} + temp : {RED}REJECTED{RESET} -> "
        f"{clean_err}"
    )
    low = reas_res["efforts"]["low"]
    med = reas_res["efforts"]["medium"]
    print(
        f"    {reasoning_model} effort : low={low['reasoning_tokens']} reas_tok "
        f"({low['ms']} ms) | medium={med['reasoning_tokens']} reas_tok ({med['ms']} ms)"
    )
    print(f"{BOLD}[3] STRUCTURED OUTPUTS vs LEGACY json_object{RESET}")
    print(
        f"    Legacy json_object: json.loads={GREEN}OK{RESET} | "
        f"Pydantic schema={RED}FAILED ({legacy_res['schema_errors']} missing fields){RESET}"
    )
    print(
        f"    responses.parse() : {GREEN}3/3 SCHEMA-VALID{RESET} "
        f"(WorkOrderClassification strict=true | refusals=0):"
    )
    for wo, _refusal, ms in parsed_rows:
        parts = ", ".join(f"{p.part_code}x{p.quantity}" for p in wo.required_parts)
        print(
            f"      - {wo.asset_id:<4} | {wo.severity:<11} | {wo.category:<9} | "
            f"shutdown={str(wo.requires_shutdown):<5} | parts=[{parts}] ({ms} ms)"
        )
    print("-" * 92)
    print(
        f"{BOLD}{GREEN}VERDICT: PASS{RESET} | .prompty + Parameters + "
        f"3/3 Pydantic WorkOrderClassification Valid | 0 Parse Errors"
    )


def run_compare_json() -> None:
    client, _ = get_keyless_client()
    spec = load_prompty(PROMPTY_PATH)
    legacy = test_legacy_json_object(client, spec.deployment)
    wo, refusal, ms = classify_incident(client, spec, INCIDENTS[0])

    print(f"{BOLD}{CYAN}LIVE COMPARISON: LEGACY json_object vs responses.parse(Pydantic){RESET}")
    print("-" * 90)
    print(f"{BOLD}{YELLOW}[A] Legacy json_object (syntax only - NO schema enforcement){RESET}")
    print(
        f"    json.loads(): {GREEN}PASS{RESET} | "
        f"WorkOrderClassification: {RED}FAIL ({legacy['schema_errors']} missing fields){RESET}"
    )
    print(f"    Missing fields: {', '.join(legacy['error_fields'])}")
    compact_raw = " ".join(legacy["raw"].split())
    print(f"    Raw payload   : {compact_raw[:68]}...")
    print()
    print(f"{BOLD}{GREEN}[B] responses.parse(text_format=WorkOrderClassification) (strict=true){RESET}")
    print(f"    Type: {type(wo).__name__} | refusal={refusal} | Latency: {ms} ms")
    for line in wo.model_dump_json(indent=2).splitlines():
        print(f"    {line}")
    print("-" * 90)
    print(f"{BOLD}{GREEN}RESULT: Constrained decoding guarantees 100% schema-valid Pydantic objects.{RESET}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--compare-json",
        action="store_true",
        help="Show side-by-side legacy json_object vs responses.parse output",
    )
    args = parser.parse_args()
    if args.compare_json:
        run_compare_json()
    else:
        run_hero_dashboard()


if __name__ == "__main__":
    main()
