# Lesson 1.3 — Choosing the Right Microsoft Foundry Models, Services & Grounding Strategy

**Exam AI-103 Coverage:** Domain 1 — D1.1 (Models), D1.2 (Foundry Services), D1.3 (Retrieval & Indexing), D1.4 (Agent Memory, Tools & Protocols)

## Contents

- [`architecture/decision_advisor.py`](architecture/decision_advisor.py) — Runnable Pydantic v2 CLI that maps Meridian FieldOps AI workloads across Exam AI-103 D1.1–D1.4.
- [`architecture/meridian-architecture-matrix.md`](architecture/meridian-architecture-matrix.md) — Quick-reference study table comparing primary Microsoft Foundry choices and switch triggers.
- [`lesson-notes.md`](lesson-notes.md) — Concise lesson notes, CLI verification commands, key terms, and exam checkpoints.

## Quick Start

From your `meridian-fieldops` project root (with `uv` and `pydantic` installed from Lesson 1.2):

```bash
uv run python architecture/decision_advisor.py
```

Expected final line:

```text
[PASS] 4/4 Meridian workloads mapped to Exam AI-103 D1.1-D1.4.
```

## Azure CLI Verification Commands (Region: `eastus2`)

Count deployable Microsoft Foundry (`AIServices`) model versions without printing account metadata:

```bash
az cognitiveservices model list -l eastus2 \
  --query "length([?kind=='AIServices'])" -o tsv
```

Inspect available `Phi-4` small language models:

```bash
az cognitiveservices model list -l eastus2 \
  --query "[?kind=='AIServices' && contains(model.name, 'Phi-4')].{Model:model.name, Version:model.version, Format:model.format}" \
  -o table
```
