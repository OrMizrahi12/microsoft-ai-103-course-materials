# Study Notes — Lesson 6.3: Multimodal Visual Understanding, Captions, Objects & Accessibility Alt-Text

**Exam AI-103 Objectives:**
- **D3.6:** Analyze visual context using multimodal models
- **D3.7:** Produce concise and detailed captions for single and multiple images
- **D3.8:** Question-answering grounded in visual evidence
- **D3.9:** Alt-text and extended descriptions for accessibility
- **D3.13:** Identify objects, components, or regions

---

## 1. Keyless Dual-SDK Architecture on One `AIServices` Endpoint

When `disableLocalAuth=true` is enforced on a Microsoft Foundry `AIServices` (`S0`) resource, one `DefaultAzureCredential` authenticates both SDKs with zero API keys:

- **Foundry Responses API (`openai` SDK):** Pass `get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")` as `api_key` with `base_url="https://<resource>.openai.azure.com/openai/v1/"`.
- **Azure AI Vision Image Analysis 4.0 (`azure-ai-vision-imageanalysis`):** Pass `credential=credential` directly to `ImageAnalysisClient(endpoint="https://<resource>.cognitiveservices.azure.com", credential=credential)`.

---

## 2. Multimodal LLM vs. Azure AI Vision 4.0 (D3.6 & D3.13)

| Capability | Multimodal LLM (`gpt-4.1` / `gpt-4.1-mini` via Responses API) | Azure AI Vision 4.0 (`ImageAnalysisClient`) |
|---|---|---|
| **Strengths** | Semantic reasoning, multi-image before/after diffs, grounded Q&A, WCAG alt-text & extended descriptions | Deterministic `(x, y, w, h)` pixel bounding boxes, OCR polygons (`READ`), `OBJECTS`, `TAGS`, `SMART_CROPS`, sub-second bulk processing |
| **Limitation** | Does not natively guarantee exact deterministic pixel bounding boxes | Generic object labels miss domain context (for example, labeling an industrial pressure dial as `Wall clock` at `0.58` confidence) |
| **Best Practice** | Use `gpt-4.1-mini` for fast, low-cost single-image captions/alt-text and `gpt-4.1` for complex multi-image diffs and grounded Q&A | Combine Vision 4.0 pixel boxes with multimodal LLM domain reasoning in a **hybrid pipeline** |

> **Regional Availability Note:** Always verify Vision 4.0 feature support by region early. In `eastus2`, `OBJECTS`, `READ`, `TAGS`, and `SMART_CROPS` run natively, while Vision `CAPTION` is region-scoped.

---

## 3. Image `detail` Token Budgets & Input Transport (D3.6)

| Setting | Token Accounting | Observed Measurement (Gauge Image) | Recommended Use Case |
|---|---|---:|---|
| `detail="low"` | Fixed `85` image tokens (+ text tokens) | `101` total input tokens | Triage, layout checks, coarse visual classification |
| `detail="high"` | `512x512` tiles × `170` tokens + `85` base tokens (+ text tokens) | `1,121` total input tokens (`+1,020` / `11.1x`) | Reading fine gauge markings, dense diagrams, small labels |

### Transport Selection
- **Base64 Data URI (`data:image/png;base64,...`):** Best for local or private in-memory bytes without creating public links.
- **Short-Lived Read-Only Blob SAS URL:** Best when large images already reside in Azure Blob Storage and you want to avoid base64 payload inflation.

---

## 4. WCAG 2.2 Accessibility Alt-Text & Extended Descriptions (D3.7 & D3.9)

Never rely on prompt instructions alone for accessibility compliance. Pair `client.responses.parse(..., text_format=AccessibilityDescription)` with deterministic validation in code (`validate_wcag_alt_text`):

1. **`alt_text` Length:** Enforce `<= 125` characters (measured live: `93/125` characters).
2. **Anti-Pattern Guard:** Programmatically reject redundant openers (`"Image of"`, `"Picture of"`, `"Photo of"`, `"Diagram of"`, `"Graphic of"`).
3. **Layered Accessibility Output:** Separate `concise_caption` (short summary), `alt_text` (screen-reader primary text), and `extended_description` (2–3 structured sentences capturing exact numeric readings and alarm states).

---

## 5. Grounded Visual Q&A & Clean Abstention (D3.8)

To prevent hallucinated measurements or fabricated equipment serial numbers from entering maintenance work orders:

- Require the model to answer **strictly from visible pixels** in the system prompt.
- Enforce a structured schema (`GroundedVisualQA`: `answerable: bool`, `answer: str`, `visual_evidence: str`).
- Require literal `NOT_VISIBLE_IN_IMAGE` (`answerable=False`, `visual_evidence="None visible"`) whenever a requested detail is out of frame.
- Validate prompts interactively in the **Microsoft Foundry Portal Playground** (`gpt-4.1-mini` / `gpt-4.1` chat upload) before promoting them into Python Responses API code.
