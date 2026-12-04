# Lesson 8.3 Study Notes — Azure AI Document Intelligence (Exam AI-103 Objective D5.6)

## 1. Keyless Architecture on Microsoft Foundry (`$0.00/day` Idle)
- A single **Microsoft Foundry `AIServices` (`S0`)** resource serves Azure AI Document Intelligence natively alongside your Foundry OpenAI model deployments (`gpt-4.1-mini`) — no separate Document Intelligence resource or hourly idle fee is required.
- Enforce `disableLocalAuth = true` and authenticate every SDK client with **`DefaultAzureCredential`**:
  ```python
  from azure.identity import DefaultAzureCredential
  from azure.ai.documentintelligence import (
      DocumentIntelligenceClient,
      DocumentIntelligenceAdministrationClient,
  )

  credential = DefaultAzureCredential()
  client = DocumentIntelligenceClient(endpoint=DOCINTEL_ENDPOINT, credential=credential)
  admin = DocumentIntelligenceAdministrationClient(endpoint=DOCINTEL_ENDPOINT, credential=credential)
  ```

## 2. Core SDK Patterns (`azure-ai-documentintelligence==1.0.2`)

### Stage 1 — `prebuilt-read` vs `prebuilt-layout` (RAG Markdown + Selection Marks)
- **`prebuilt-read`**: Fast word-level OCR and per-word confidence scores (`page.words`). Returns **0 tables** and **0 checkbox selection marks**.
- **`prebuilt-layout`**: Structural extraction preserving headings, tables (`tables`), key-value pairs (`DocumentAnalysisFeature.KEY_VALUE_PAIRS`), checkbox states (`selection_marks`: `"selected"` vs `"unselected"`), and RAG-ready Markdown (`DocumentContentFormat.MARKDOWN`):
  ```python
  from azure.ai.documentintelligence.models import (
      DocumentAnalysisFeature,
      DocumentContentFormat,
  )

  poller = client.begin_analyze_document(
      "prebuilt-layout",
      body=fh,
      features=[DocumentAnalysisFeature.KEY_VALUE_PAIRS],
      output_content_format=DocumentContentFormat.MARKDOWN,
  )
  result = poller.result()
  markdown_text = result.content
  ```
- **Safety Control Pattern**: Inspect every `mark.state` and `mark.confidence` across `page.selection_marks`. If any required safety checklist box is `"unselected"`, trigger a deterministic hold (for example, `restart_hold_triggered = True`) before downstream agents act.

### Stage 2 — `prebuilt-invoice` (Structured Fields, Line Items & Polygons)
- Extracts named financial header fields (`InvoiceId`, `PurchaseOrder`, `VendorName`, `SubTotal`, `TotalTax`, `InvoiceTotal`, `PaymentTerm`, etc.) plus structured `Items.value_array` line items.
- Retain `field.confidence` and `field.bounding_regions[0].polygon` on every extracted value so audit workflows can prove exact page coordinates.

### Stage 3 — Deterministic 3-Tier Confidence-Threshold Routing
| Confidence Band | Route | Action |
|---|---|---|
| `>= 0.90` | `AUTO_APPROVE` | Clear directly into downstream ERP / agent state |
| `0.75 – 0.89` | `LLM_CROSSCHECK` | Cross-check extracted values against `prebuilt-layout` Markdown via `gpt-4.1-mini` (`responses.parse(..., temperature=0, text_format=CrossCheckBatch)`) |
| `< 0.75` | `HITL_REVIEW` | Escalate to human-in-the-loop review queue; never auto-write noisy scans |

## 3. Exam AI-103 D5.6 Model Selection Decision Matrix
| Model Family | Core Capability | Best Fit on Exam AI-103 |
|---|---|---|
| `prebuilt-read` | Dense OCR words, lines, languages | Fast plain text digitization when tables/checkboxes are not needed |
| `prebuilt-layout` | Tables, checkboxes, key-value pairs, `MARKDOWN` | RAG chunking pipelines, SOPs, inspection checklists |
| `prebuilt-invoice` / `prebuilt-receipt` | Named financial totals, vendor fields & line items | Standard AP invoices, purchase receipts, expense workflows |
| **Custom Template** | Fixed-layout custom forms (`>= 5` labeled samples) | Proprietary forms with consistent visual templates |
| **Custom Neural** | Deep-learning extraction across varying layouts | Semi-structured or unstructured proprietary documents |
| **Composed Model** | Bundles up to **100** custom/prebuilt models behind 1 ID | Auto-classifying and routing mixed incoming document types |

## 4. Admin Inspection & Resource Quotas
- Query `DocumentIntelligenceAdministrationClient.get_resource_details()` and `list_models()` keyless to verify registered prebuilt models, custom document model capacity (`0 / 100,000`), and annual custom neural build quota (`0 / 20`).

## 5. Recorded Live Reference Metrics (Lesson 8.3)
- **Work Order (`meridian_pump_p14_workorder.pdf`):** `prebuilt-read` `134` words (`0.9911` mean conf, `6,038 ms`) · `prebuilt-layout` `5x5` table (`25` cells), `15` KV pairs, `1,217` Markdown chars, `4` selection marks (`3x / 1o` -> `RESTART HOLD`, `4,551 ms`).
- **Invoice (`meridian_pump_p14_invoice.pdf`):** `prebuilt-invoice` `12` header fields + `3` line items (`$4,842.00`, `7,680 ms`) -> **8** `AUTO_APPROVE`, **3** `LLM_CROSSCHECK` (`3/3` verified by `gpt-4.1-mini` in `4,788 ms`), **1** `HITL_REVIEW` (`PaymentTerm='Net 30 |'` at `0.416`).
- **Audit Gate:** `66` live models, `disableLocalAuth=True`, `Boundaries=True`, `Manifest Parity=True`, `LOTO Restart Hold=True`, `$0.00/day` idle (`27.7s`).
