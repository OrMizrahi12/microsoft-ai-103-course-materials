# Lesson 1.2 — Clean Developer Workstation Setup: Python, `uv`, Azure CLI, VS Code & Foundry Toolkit

Welcome to the companion materials for **Section 1, Lesson 2** of *Microsoft AI-103: Developing AI Apps and Agents on Azure*.

## What Is Inside

- [lesson-notes.md](lesson-notes.md) — Complete structured notes covering every layer built in this lesson, key terms, engineering decisions, and recall checkpoints.
- [workstation-setup-cheatsheet.md](workstation-setup-cheatsheet.md) — Copy-pasteable commands for Linux, macOS, and Windows to install `uv`, Python 3.12, Azure CLI, Visual Studio Code, and the Foundry Toolkit extension.
- [meridian-fieldops/](meridian-fieldops/) — Runnable starter workspace (`pyproject.toml`, `.gitignore`, `.env.example`, `main.py`) to verify your Python runtime, Pydantic configuration, and live Azure CLI connection in one pass.

## Quick Start

```bash
cd meridian-fieldops
uv sync
uv run python main.py
```

Expected output once your Azure CLI is signed in and `rg-meridian-ai103` exists in `eastus2`:

```text
[PASS] Python runtime : 3.12.16
[PASS] Pydantic config: region=eastus2, model=gpt-5-mini
[PASS] Azure CLI group: rg-meridian-ai103 (eastus2 - Succeeded)
[READY] Meridian FieldOps AI workstation verified.
```

> **Secret Hygiene Reminder:** Never place real keys or private endpoints inside `.env.example`. Copy `.env.example` to `.env` for local secrets — `.gitignore` keeps `.env` and `.env.local` out of Git.
