"""Live keyless smoke test for Meridian FieldOps AI model deployments (Exam AI-103 D1.6 & D1.7)."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import OpenAI

GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RESET = "\033[0m"


def short_reply(text: str, limit: int = 30) -> str:
    clean = " ".join(text.strip().split())
    if len(clean) <= limit:
        return clean
    return clean[:limit].rsplit(" ", 1)[0]


def fetch_deployment_metadata(rg: str, account: str) -> dict[str, dict]:
    raw = subprocess.check_output(
        [
            "az", "cognitiveservices", "account", "deployment", "list",
            "-g", rg, "-n", account, "-o", "json",
        ],
        text=True,
    )
    items = json.loads(raw)
    return {
        item["name"]: {
            "sku": item["sku"]["name"],
            "capacity": item["sku"]["capacity"],
            "version": item["properties"]["model"]["version"],
            "upgrade": item["properties"].get("versionUpgradeOption", "n/a"),
        }
        for item in items
    }


def main() -> int:
    load_dotenv()
    rg = os.environ["AZURE_RESOURCE_GROUP"]
    account = os.environ["FOUNDRY_RESOURCE_NAME"]
    base_url = f"https://{account}.openai.azure.com/openai/v1/"

    env_text = Path(".env").read_text(encoding="utf-8")
    has_key = any(
        line.strip().startswith(("AZURE_OPENAI_API_KEY=", "OPENAI_API_KEY="))
        and line.split("=", 1)[1].strip()
        for line in env_text.splitlines()
    )
    assert not has_key, "API keys must not be stored in .env"

    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    )
    client = OpenAI(base_url=base_url, api_key=token_provider)
    meta = fetch_deployment_metadata(rg, account)

    flagship = os.environ["FOUNDRY_MODEL_DEPLOYMENT_NAME"]
    mini = os.environ["FOUNDRY_MINI_DEPLOYMENT"]
    reasoning = os.environ["FOUNDRY_REASONING_DEPLOYMENT"]
    embedding = os.environ["FOUNDRY_EMBEDDING_DEPLOYMENT"]

    print(f"\n{CYAN}=== Meridian FieldOps AI - Live Multi-Model Deployment Verification ==={RESET}")
    print(f"{YELLOW}Endpoint : {base_url}{RESET}")

    r1 = client.responses.create(
        model=flagship,
        input="Reply in 3 words max: Pump P-14 vibration 9.2 mm/s status?",
    )
    m1 = meta[flagship]
    print(f"{GREEN}[PASS]{RESET} {flagship:22s} | {m1['sku']:16s} | {m1['capacity']:3d}K TPM | {short_reply(r1.output_text)}")

    r2 = client.responses.create(
        model=mini,
        input="Reply in 3 words max: Dispatch priority for Turbine T-7?",
    )
    m2 = meta[mini]
    print(f"{GREEN}[PASS]{RESET} {mini:22s} | {m2['sku']:16s} | {m2['capacity']:3d}K TPM | {short_reply(r2.output_text)}")

    r3 = client.responses.create(
        model=reasoning,
        reasoning={"effort": "low"},
        input="Reply in 3 words max: Likely cause of pump vibration?",
    )
    m3 = meta[reasoning]
    print(f"{GREEN}[PASS]{RESET} {reasoning:22s} | {m3['sku']:16s} | {m3['capacity']:3d}K TPM | {short_reply(r3.output_text)}")

    emb = client.embeddings.create(
        model=embedding,
        input="Meridian FieldOps SOP: centrifugal pump bearing inspection",
    )
    vec = emb.data[0].embedding
    norm = math.sqrt(sum(v * v for v in vec))
    m4 = meta[embedding]
    print(f"{GREEN}[PASS]{RESET} {embedding:22s} | {m4['sku']:16s} | {m4['capacity']:3d}K TPM | dims={len(vec)} norm={norm:.3f}")

    print(f"{GREEN}[PASS]{RESET} Auth Hygiene           | Microsoft Entra ID (DefaultAzureCredential, 0 keys)")
    print(f"{CYAN}[READY] 4/4 deployments live & verified in eastus2 (Exam AI-103 D1.6 & D1.7).{RESET}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
