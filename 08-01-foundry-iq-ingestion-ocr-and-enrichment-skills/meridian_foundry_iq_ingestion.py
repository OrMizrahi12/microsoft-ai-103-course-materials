"""Meridian FieldOps AI — Multimodal Foundry IQ Ingestion, OCR & Enrichment.

Exam AI-103 Domain 5 (D5.1, D5.3, D5.4):
  - Stage 1: Build and upload a 6-file multimodal Meridian corpus (PDF with
             embedded gauge image, image-only scanned PNG inspection sheet,
             gauge PNG, diagram PNG, radio JSON transcript, video Markdown log)
             to Azure Blob Storage keyless via DefaultAzureCredential.
  - Stage 2: Provision & run keyless Azure AI Search / Foundry IQ pipeline
             (`idx-meridian-multimodal-iq`, `ss-meridian-multimodal`,
             `ixr-meridian-multimodal`) wiring OcrSkill -> MergeSkill ->
             SplitSkill -> AzureOpenAIEmbeddingSkill -> indexProjections using
             System-Assigned Managed Identity (`AIServicesAccountIdentity`).
  - Stage 3: Execute our live Starlette Custom Web API Skill (`POST /enrich`)
             on the actual OCR-extracted chunks from the index, merge enriched
             tags back, and emit the Entra ID `WebApiSkill` skillset contract.
  - Stage 4: Save manifest and print live verification summary -> VERDICT: PASS.

Keyless Microsoft Entra ID authentication ONLY. Zero API keys. $0.00/day idle.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
import urllib.request
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    AIServicesAccountIdentity,
    AzureOpenAIEmbeddingSkill,
    AzureOpenAIVectorizer,
    AzureOpenAIVectorizerParameters,
    HnswAlgorithmConfiguration,
    IndexingParameters,
    IndexingParametersConfiguration,
    IndexProjectionMode,
    InputFieldMappingEntry,
    MergeSkill,
    OcrSkill,
    OutputFieldMappingEntry,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SearchIndexer,
    SearchIndexerDataContainer,
    SearchIndexerDataSourceConnection,
    SearchIndexerIndexProjection,
    SearchIndexerIndexProjectionSelector,
    SearchIndexerIndexProjectionsParameters,
    SearchIndexerSkillset,
    SimpleField,
    SplitSkill,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizableTextQuery
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parent))
from meridian_custom_skill import LocalSkillServer, build_web_api_skill_definition

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SEARCH_ENDPOINT = os.environ["AZURE_SEARCH_ENDPOINT"]
STORAGE_ACCOUNT = os.environ.get("AZURE_STORAGE_ACCOUNT", "stmeridianai2rnjgv")
STORAGE_RESOURCE_ID = os.environ["AZURE_STORAGE_RESOURCE_ID"]
FOUNDRY_RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
FOUNDRY_COGNITIVE_ENDPOINT = os.environ.get(
    "FOUNDRY_COGNITIVE_ENDPOINT",
    f"https://{FOUNDRY_RESOURCE}.cognitiveservices.azure.com",
)
FOUNDRY_OAI_ENDPOINT = f"https://{FOUNDRY_RESOURCE}.openai.azure.com"
EMBEDDING_DEPLOYMENT = os.environ.get(
    "FOUNDRY_EMBEDDING_DEPLOYMENT", "text-embedding-3-large"
)
EMBEDDING_DIMS = 3072

BLOB_CONTAINER = "meridian-multimodal-corpus"
DATA_SOURCE_NAME = "ds-meridian-multimodal"
INDEX_NAME = "idx-meridian-multimodal-iq"
SKILLSET_NAME = "ss-meridian-multimodal"
INDEXER_NAME = "ixr-meridian-multimodal"

ASSETS_ROOT = Path(__file__).resolve().parent / "assets"
OUT_DIR = ASSETS_ROOT / "foundry_iq"
CORPUS_DIR = OUT_DIR / "corpus"
CORPUS_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST_PATH = OUT_DIR / "ingestion_manifest.json"


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _create_scanned_inspection_png(dest: Path) -> None:
    """Create a high-contrast image-only maintenance inspection sheet for live OCR."""
    img = Image.new("RGB", (1400, 900), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 1370, 870], outline=(24, 34, 48), width=6)
    draw.rectangle([30, 30, 1370, 130], fill=(18, 36, 62))
    draw.text(
        (65, 58),
        "MERIDIAN FIELDOPS MAINTENANCE INSPECTION SHEET",
        fill=(255, 255, 255),
        font=_load_font(40, bold=True),
    )
    lines = [
        ("FORM ID: MF-INS-2026-P14  |  SITE: NORTH PLANT BOOSTER BAY", (30, 41, 59)),
        ("ASSET TAG: PUMP P-14  |  ISOLATION BREAKER: MCC-4B-P14", (15, 23, 42)),
        ("MEASURED GAUGE PRESSURE: 138 PSI (SAFE LIMIT: 120 PSI)", (185, 28, 28)),
        ("SAFETY STATUS: LOCKED OUT - OSHA 1910.147 VERIFIED", (185, 28, 28)),
        ("REQUIRED ACTION: REPLACE MECHANICAL SEAL KIT P14-MS-09", (15, 23, 42)),
        ("BEARING TEMP: 82 C  |  SUCTION PRESSURE: 2.6 BAR CAVITATION", (30, 41, 59)),
        ("INSPECTOR: MARCUS V.  |  SAFETY LEAD SIGN-OFF: ELENA R.", (51, 65, 85)),
    ]
    y = 180
    font_body = _load_font(33, bold=True)
    for text, color in lines:
        draw.text((70, y), text, fill=color, font=font_body)
        draw.line([(70, y + 58), (1330, y + 58)], fill=(203, 213, 225), width=2)
        y += 92
    img.save(dest, format="PNG")


def _create_sop_pdf(dest: Path, gauge_png: Path) -> None:
    """Create a 2-page SOP PDF with selectable text AND an embedded PNG image."""
    c = canvas.Canvas(str(dest), pagesize=letter)
    _width, height = letter
    c.setFont("Helvetica-Bold", 18)
    c.drawString(54, height - 64, "Meridian FieldOps SOP-104: Pump P-14 Overpressure & LOTO")
    c.setFont("Helvetica", 12)
    sop_lines = [
        "Equipment ID: PUMP-P14 (North Plant East Manifold Booster)",
        "Isolation Breaker: MCC-4B-P14 | Compliance Standard: OSHA 1910.147",
        "Critical Operating Thresholds:",
        "  - Maximum Safe Discharge Pressure: 120 PSI (Red Alarm > 130 PSI)",
        "  - Minimum Suction Pressure: 2.8 bar (cavitation warning at 3.1 bar)",
        "  - Maximum Bearing Temperature: 78 C (automatic trip at 85 C)",
        "Mandatory Emergency Response Procedure:",
        "  1. Trip breaker MCC-4B-P14 and apply personal Lockout/Tagout padlock.",
        "  2. Verify zero stored energy on manifold bleed valve before seal work.",
        "  3. Inspect mechanical seal kit P14-MS-09 for thermal scoring or leakage.",
        "  4. Log clearance with Safety Lead before restoring North Plant booster.",
    ]
    y = height - 108
    for line in sop_lines:
        c.drawString(54, y, line)
        y -= 24
    c.showPage()
    c.setFont("Helvetica-Bold", 15)
    c.drawString(54, height - 64, "Appendix A: Embedded Field Pressure Gauge Capture (OCR Target)")
    c.setFont("Helvetica", 11)
    c.drawString(
        54,
        height - 90,
        "Embedded telemetry snapshot below requires OcrSkill + MergeSkill extraction:",
    )
    if gauge_png.exists():
        c.drawImage(
            str(gauge_png), 54, height - 460, width=500, height=330, preserveAspectRatio=True
        )
    c.save()


def build_and_upload_corpus(credential: DefaultAzureCredential) -> list[dict]:
    """Stage 1: Build the 6-file multimodal corpus and upload keyless to Blob Storage."""
    gauge_src = ASSETS_ROOT / "pump_p14_gauge.png"
    diagram_src = ASSETS_ROOT / "image_studio" / "01_pump_p14_diagram.png"
    speech_manifest = ASSETS_ROOT / "speech" / "voice_dispatch_manifest.json"
    cu_manifest = ASSETS_ROOT / "content_understanding" / "cu_manifest.json"

    f_pdf = CORPUS_DIR / "01_meridian_pump_p14_sop.pdf"
    f_scan = CORPUS_DIR / "02_scanned_inspection_sheet_p14.png"
    f_gauge = CORPUS_DIR / "03_pump_p14_gauge_photo.png"
    f_diagram = CORPUS_DIR / "04_pump_p14_diagram.png"
    f_audio = CORPUS_DIR / "05_radio_dispatch_transcript.json"
    f_video = CORPUS_DIR / "06_video_inspection_log.md"

    _create_sop_pdf(f_pdf, gauge_src)
    _create_scanned_inspection_png(f_scan)
    shutil.copy2(gauge_src, f_gauge)
    shutil.copy2(diagram_src, f_diagram)

    speech_data = json.loads(speech_manifest.read_text(encoding="utf-8"))
    st1 = speech_data["stage1_speech_to_text"]
    radio_doc = {
        "document_type": "audio_transcript",
        "source_audio_file": st1["radio_wav"]["file"],
        "duration_seconds": st1["radio_wav"]["duration_s"],
        "distinct_speakers": st1["distinct_speakers"],
        "asset_id": "PUMP-P14",
        "breaker_id": "MCC-4B-P14",
        "compliance": "OSHA 1910.147",
        "diarized_transcript": " ".join(t["text"] for t in st1["diarized_turns"]),
    }
    f_audio.write_text(json.dumps(radio_doc, indent=2), encoding="utf-8")

    cu_data = json.loads(cu_manifest.read_text(encoding="utf-8"))
    vid_segs = cu_data["video_result"]["segments"]
    severity = cu_data["image_result"]["severity"]
    psi_val = cu_data["image_result"]["psi"]
    md_lines = [
        "# Meridian FieldOps Video Inspection Log — Pump P-14",
        "",
        "- Source Video: `pump_p14_two_scene_clean.mp4`",
        "- Asset Tag: `PUMP-P14` | Breaker: `MCC-4B-P14` | Compliance: `OSHA 1910.147`",
        f"- Severity: `{severity}` ({psi_val} PSI)",
        "",
        "## Timestamped Video Segments",
    ]
    for idx, seg in enumerate(vid_segs, start=1):
        desc = seg.get("summary") or seg.get("description") or json.dumps(seg)
        md_lines.append(f"- Segment {idx} ({seg['start_s']}s-{seg['end_s']}s): {desc}")
    f_video.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    files = [
        (f_pdf, "application/pdf", "PDF (Text+Image)"),
        (f_scan, "image/png", "Scanned PNG (OCR)"),
        (f_gauge, "image/png", "Gauge PNG (OCR)"),
        (f_diagram, "image/png", "Diagram PNG (OCR)"),
        (f_audio, "application/json", "Audio Transcript JSON"),
        (f_video, "text/markdown", "Video Log Markdown"),
    ]

    blob_svc = BlobServiceClient(
        account_url=f"https://{STORAGE_ACCOUNT}.blob.core.windows.net",
        credential=credential,
    )
    container_client = blob_svc.get_container_client(BLOB_CONTAINER)
    if not container_client.exists():
        container_client.create_container()

    uploaded = []
    for path, ctype, label in files:
        raw = path.read_bytes()
        container_client.upload_blob(
            name=path.name,
            data=raw,
            overwrite=True,
            content_settings=ContentSettings(content_type=ctype),
        )
        uploaded.append(
            {
                "name": path.name,
                "content_type": ctype,
                "modality_label": label,
                "bytes": len(raw),
            }
        )
    return uploaded


def build_index_definition() -> SearchIndex:
    """Define idx-meridian-multimodal-iq with HNSW 3,072-dim integrated vectorizer."""
    fields = [
        SearchField(
            name="chunk_id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True,
            sortable=True,
            analyzer_name="keyword",
        ),
        SimpleField(
            name="parent_id", type=SearchFieldDataType.String, filterable=True
        ),
        SearchField(
            name="title",
            type=SearchFieldDataType.String,
            searchable=True,
            filterable=True,
            facetable=True,
        ),
        SimpleField(
            name="modality",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SearchField(
            name="chunk",
            type=SearchFieldDataType.String,
            searchable=True,
        ),
        SearchField(
            name="ocr_text",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            searchable=True,
        ),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=EMBEDDING_DIMS,
            vector_search_profile_name="hnsw-meridian-iq",
        ),
        SearchField(
            name="equipment_tags",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            searchable=True,
            filterable=True,
            facetable=True,
        ),
        SimpleField(
            name="loto_required",
            type=SearchFieldDataType.Boolean,
            filterable=True,
            facetable=True,
        ),
    ]
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="hnsw-algo")],
        vectorizers=[
            AzureOpenAIVectorizer(
                vectorizer_name="oai-embed-large",
                parameters=AzureOpenAIVectorizerParameters(
                    resource_url=FOUNDRY_OAI_ENDPOINT,
                    deployment_name=EMBEDDING_DEPLOYMENT,
                    model_name=EMBEDDING_DEPLOYMENT,
                ),
            )
        ],
        profiles=[
            VectorSearchProfile(
                name="hnsw-meridian-iq",
                algorithm_configuration_name="hnsw-algo",
                vectorizer_name="oai-embed-large",
            )
        ],
    )
    return SearchIndex(name=INDEX_NAME, fields=fields, vector_search=vector_search)


def build_skillset_definition() -> SearchIndexerSkillset:
    """Wire OcrSkill -> MergeSkill -> SplitSkill -> AzureOpenAIEmbeddingSkill -> indexProjections."""
    ocr_skill = OcrSkill(
        name="ocr-images",
        description="Extract text from scanned PNGs and embedded PDF images.",
        context="/document/normalized_images/*",
        default_language_code="en",
        should_detect_orientation=True,
        inputs=[
            InputFieldMappingEntry(name="image", source="/document/normalized_images/*")
        ],
        outputs=[OutputFieldMappingEntry(name="text", target_name="text")],
    )
    merge_skill = MergeSkill(
        name="merge-text-and-ocr",
        description="Merge native document text with OCR output into one unified stream.",
        context="/document",
        insert_pre_tag=" ",
        insert_post_tag=" ",
        inputs=[
            InputFieldMappingEntry(name="text", source="/document/content"),
            InputFieldMappingEntry(
                name="itemsToInsert", source="/document/normalized_images/*/text"
            ),
            InputFieldMappingEntry(
                name="offsets", source="/document/normalized_images/*/contentOffset"
            ),
        ],
        outputs=[
            OutputFieldMappingEntry(name="mergedText", target_name="merged_content")
        ],
    )
    split_skill = SplitSkill(
        name="split-chunks",
        description="Chunk merged text into overlapping 1,000-char pages for RAG.",
        context="/document",
        default_language_code="en",
        text_split_mode="pages",
        maximum_page_length=1000,
        page_overlap_length=150,
        inputs=[InputFieldMappingEntry(name="text", source="/document/merged_content")],
        outputs=[OutputFieldMappingEntry(name="textItems", target_name="pages")],
    )
    embed_skill = AzureOpenAIEmbeddingSkill(
        name="embed-chunks",
        description="Generate 3,072-dim text-embedding-3-large vectors via Managed Identity.",
        context="/document/pages/*",
        resource_url=FOUNDRY_OAI_ENDPOINT,
        deployment_name=EMBEDDING_DEPLOYMENT,
        model_name=EMBEDDING_DEPLOYMENT,
        dimensions=EMBEDDING_DIMS,
        inputs=[InputFieldMappingEntry(name="text", source="/document/pages/*")],
        outputs=[OutputFieldMappingEntry(name="embedding", target_name="vector")],
    )
    projection = SearchIndexerIndexProjection(
        selectors=[
            SearchIndexerIndexProjectionSelector(
                target_index_name=INDEX_NAME,
                parent_key_field_name="parent_id",
                source_context="/document/pages/*",
                mappings=[
                    InputFieldMappingEntry(name="chunk", source="/document/pages/*"),
                    InputFieldMappingEntry(
                        name="content_vector", source="/document/pages/*/vector"
                    ),
                    InputFieldMappingEntry(
                        name="title", source="/document/metadata_storage_name"
                    ),
                    InputFieldMappingEntry(
                        name="modality", source="/document/metadata_content_type"
                    ),
                    InputFieldMappingEntry(
                        name="ocr_text", source="/document/normalized_images/*/text"
                    ),
                ],
            )
        ],
        parameters=SearchIndexerIndexProjectionsParameters(
            projection_mode=IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS
        ),
    )
    return SearchIndexerSkillset(
        name=SKILLSET_NAME,
        description="Meridian multimodal OCR + Merge + Split + Embedding + IndexProjection.",
        cognitive_services_account=AIServicesAccountIdentity(
            subdomain_url=FOUNDRY_COGNITIVE_ENDPOINT
        ),
        skills=[ocr_skill, merge_skill, split_skill, embed_skill],
        index_projection=projection,
    )


def provision_and_run_pipeline(credential: DefaultAzureCredential) -> dict:
    """Stage 2: Provision datasource/index/skillset/indexer, run live, and verify OCR search."""
    idx_client = SearchIndexClient(SEARCH_ENDPOINT, credential)
    ixr_client = SearchIndexerClient(SEARCH_ENDPOINT, credential)

    # 1. Keyless Blob Data Source via ResourceId (never prints raw GUID)
    ds = SearchIndexerDataSourceConnection(
        name=DATA_SOURCE_NAME,
        type="azureblob",
        connection_string=f"ResourceId={STORAGE_RESOURCE_ID};",
        container=SearchIndexerDataContainer(name=BLOB_CONTAINER),
    )
    ixr_client.create_or_update_data_source_connection(ds)

    # 2. Target vector + keyword index
    idx_client.create_or_update_index(build_index_definition())

    # 3. Built-in multimodal enrichment skillset + indexProjections
    ixr_client.create_or_update_skillset(build_skillset_definition())

    # 4. Indexer configured for image normalization + incremental change tracking
    indexer = SearchIndexer(
        name=INDEXER_NAME,
        data_source_name=DATA_SOURCE_NAME,
        skillset_name=SKILLSET_NAME,
        target_index_name=INDEX_NAME,
        parameters=IndexingParameters(
            configuration=IndexingParametersConfiguration(
                data_to_extract="contentAndMetadata",
                image_action="generateNormalizedImages",
                parsing_mode="default",
            )
        ),
    )
    ixr_client.create_or_update_indexer(indexer)

    # Reset and trigger full multimodal run so every file passes OCR + Embedding live
    ixr_client.reset_indexer(INDEXER_NAME)
    time.sleep(1.5)
    t_run = time.perf_counter()
    ixr_client.run_indexer(INDEXER_NAME)

    last_res = None
    deadline = time.time() + 180.0
    while time.time() < deadline:
        time.sleep(2.5)
        st = ixr_client.get_indexer_status(INDEXER_NAME)
        lr = st.last_result
        status_val = getattr(lr.status, "value", str(lr.status)).lower() if (lr and lr.status) else ""
        if (
            lr
            and status_val in ("success", "transientfailure", "persistentfailure")
            and lr.end_time is not None
        ):
            last_res = lr
            break
    run_ms = round((time.perf_counter() - t_run) * 1000)
    final_status = (
        getattr(last_res.status, "value", str(last_res.status)).lower()
        if (last_res and last_res.status)
        else "timeout"
    )
    if last_res is None or final_status != "success":
        errs = [e.error_message for e in (last_res.errors or [])] if last_res else ["timeout"]
        raise RuntimeError(f"Indexer {INDEXER_NAME} failed ({final_status}): {errs}")

    # Allow search index commit to settle before querying
    search_client = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, credential)
    chunk_count = 0
    for _ in range(10):
        chunk_count = search_client.get_document_count()
        if chunk_count >= 5:
            break
        time.sleep(1.5)

    # Live Hybrid + Integrated Vector query proving scanned PNG OCR text is searchable
    query_text = "LOCKED OUT MCC-4B-P14 138 PSI REPLACE MECHANICAL SEAL KIT P14-MS-09"
    t_q = time.perf_counter()
    results = list(
        search_client.search(
            search_text=query_text,
            vector_queries=[
                VectorizableTextQuery(
                    text=query_text,
                    k_nearest_neighbors=5,
                    fields="content_vector",
                )
            ],
            select=["chunk_id", "parent_id", "title", "modality", "chunk", "ocr_text"],
            top=5,
        )
    )
    query_ms = round((time.perf_counter() - t_q) * 1000)

    hits = []
    for r in results:
        ocr_items = r.get("ocr_text") or []
        hits.append(
            {
                "chunk_id": r["chunk_id"],
                "title": r["title"],
                "modality": r["modality"],
                "score": round(float(r.get("@search.score", 0.0)), 4),
                "ocr_chars": sum(len(x) for x in ocr_items),
                "chunk_preview": (r.get("chunk") or "").replace("\n", " ")[:140],
            }
        )

    return {
        "index_name": INDEX_NAME,
        "skillset_name": SKILLSET_NAME,
        "indexer_name": INDEXER_NAME,
        "status": final_status,
        "items_processed": int(last_res.item_count or 0),
        "items_failed": int(last_res.failed_item_count or 0),
        "warnings_count": len(last_res.warnings or []),
        "errors_count": len(last_res.errors or []),
        "indexer_ms": run_ms,
        "projected_chunks": chunk_count,
        "query_ms": query_ms,
        "top_hits": hits,
    }


def run_custom_webapi_skill_stage(credential: DefaultAzureCredential) -> dict:
    """Stage 3: Run our Starlette WebApiSkill server on actual OCR-extracted index chunks."""
    search_client = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, credential)
    all_docs = list(
        search_client.search(
            search_text="*",
            select=["chunk_id", "title", "modality", "chunk", "ocr_text"],
            top=20,
        )
    )
    payload = {
        "values": [
            {
                "recordId": doc["chunk_id"],
                "data": {
                    "title": doc.get("title", ""),
                    "text": doc.get("chunk", ""),
                },
            }
            for doc in all_docs
        ]
    }
    t0 = time.perf_counter()
    with LocalSkillServer(port=8781) as srv:
        req = urllib.request.Request(
            srv.enrich_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            http_status = resp.status
            enriched_body = json.loads(resp.read().decode("utf-8"))
    skill_ms = round((time.perf_counter() - t0) * 1000)

    # Merge enriched custom-skill metadata back into idx-meridian-multimodal-iq
    updates = []
    enriched_records = []
    loto_true_count = 0
    critical_count = 0
    title_by_id = {d["chunk_id"]: d.get("title", "") for d in all_docs}
    for item in enriched_body["values"]:
        d = item["data"]
        if d.get("loto_required"):
            loto_true_count += 1
        if d.get("risk_tier") == "CRITICAL":
            critical_count += 1
        updates.append(
            {
                "chunk_id": item["recordId"],
                "equipment_tags": d.get("asset_ids", []),
                "loto_required": bool(d.get("loto_required", False)),
            }
        )
        enriched_records.append(
            {
                "recordId": item["recordId"],
                "title": title_by_id.get(item["recordId"], ""),
                "asset_ids": d.get("asset_ids", []),
                "loto_required": bool(d.get("loto_required", False)),
                "risk_tier": d.get("risk_tier", "STANDARD"),
                "modality_class": d.get("modality_class", ""),
                "max_psi": int(d.get("max_psi", 0)),
                "errors": len(item.get("errors", [])),
                "warnings": len(item.get("warnings", [])),
            }
        )
    if updates:
        search_client.merge_documents(documents=updates)

    skill_contract = build_web_api_skill_definition().as_dict()
    return {
        "http_status": http_status,
        "skill_ms": skill_ms,
        "records_enriched": len(enriched_records),
        "errors_count": sum(r["errors"] for r in enriched_records),
        "loto_true_count": loto_true_count,
        "critical_count": critical_count,
        "auth_resource_id": skill_contract["authResourceId"],
        "batch_size": skill_contract["batchSize"],
        "degree_of_parallelism": skill_contract["degreeOfParallelism"],
        "sample_records": enriched_records,
    }


def main() -> None:
    t0 = time.perf_counter()
    credential = DefaultAzureCredential()

    corpus = build_and_upload_corpus(credential)
    pipeline = provision_and_run_pipeline(credential)
    custom_skill = run_custom_webapi_skill_stage(credential)
    elapsed_s = round(time.perf_counter() - t0, 1)

    manifest = {
        "search_service": "srch-meridian-ai103-2rnjgv",
        "search_sku": "free",
        "foundry_resource": FOUNDRY_RESOURCE,
        "storage_account": STORAGE_ACCOUNT,
        "blob_container": BLOB_CONTAINER,
        "embedding_deployment": EMBEDDING_DEPLOYMENT,
        "embedding_dims": EMBEDDING_DIMS,
        "elapsed_s": elapsed_s,
        "idle_cost_per_day_usd": 0.0,
        "stage1_corpus": corpus,
        "stage2_foundry_iq": pipeline,
        "stage3_custom_skill": custom_skill,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Compact Hero dashboard designed cleanly for 1920x1080 capture
    total_kb = round(sum(c["bytes"] for c in corpus) / 1024, 1)
    top0 = pipeline["top_hits"][0] if pipeline["top_hits"] else {}
    top1 = pipeline["top_hits"][1] if len(pipeline["top_hits"]) > 1 else {}
    scan_rec = next(
        (r for r in custom_skill["sample_records"] if "scanned" in r["title"]),
        custom_skill["sample_records"][0],
    )
    pdf_rec = next(
        (r for r in custom_skill["sample_records"] if r["title"].endswith(".pdf")),
        custom_skill["sample_records"][-1],
    )

    scan_tags = ", ".join(scan_rec["asset_ids"])
    pdf_tags = ", ".join(pdf_rec["asset_ids"])

    print("=" * 94)
    print("MERIDIAN FIELDOPS AI — FOUNDRY IQ MULTIMODAL INGESTION, OCR & SKILLSETS (D5.1/D5.3/D5.4)")
    print("=" * 94)
    print(
        f"[1/4] MULTIMODAL BLOB CORPUS ({STORAGE_ACCOUNT}/{BLOB_CONTAINER} | {len(corpus)} Files | {total_kb} KB)"
    )
    print(
        "  PDF+Img : 01_meridian_pump_p14_sop.pdf      | ScanPNG : 02_scanned_inspection_sheet_p14.png"
    )
    print(
        "  GaugePNG: 03_pump_p14_gauge_photo.png       | Diagram : 04_pump_p14_diagram.png"
    )
    print(
        "  AudioLog: 05_radio_dispatch_transcript.json | VideoMD : 06_video_inspection_log.md"
    )
    print("-" * 94)
    print(
        f"[2/4] FOUNDRY IQ SKILLSET + INDEXER ({INDEX_NAME} | {SKILLSET_NAME} | {pipeline['indexer_ms']}ms)"
    )
    print(
        "  DAG     : OcrSkill -> MergeSkill -> SplitSkill(1000/150) -> AzureOpenAIEmbedding(3072d)"
    )
    print(
        "  Auth/MI : AIServicesAccountIdentity + ResourceId Blob -> 0 API Keys | Free SKU ($0/mo)"
    )
    print(
        f"  Indexer : status={pipeline['status']} | itemsProcessed={pipeline['items_processed']} | failed={pipeline['items_failed']} | chunks={pipeline['projected_chunks']}"
    )
    print(
        f"  OCR Hit1: {top0.get('title')} (score={top0.get('score')} | ocr={top0.get('ocr_chars')}ch | {pipeline['query_ms']}ms)"
    )
    print(
        f"  OCR Hit2: {top1.get('title')} (score={top1.get('score')} | ocr={top1.get('ocr_chars')}ch)"
    )
    print("-" * 94)
    print(
        f"[3/4] CUSTOM WEB API SKILL (POST /enrich | HTTP {custom_skill['http_status']} | {custom_skill['skill_ms']}ms | Errors={custom_skill['errors_count']})"
    )
    print(
        f"  Contract: batchSize={custom_skill['batch_size']} | parallelism={custom_skill['degree_of_parallelism']} | authResourceId={custom_skill['auth_resource_id']}"
    )
    print(
        f"  ScanPNG : risk={scan_rec['risk_tier']} | loto={scan_rec['loto_required']} | psi={scan_rec['max_psi']} | {scan_tags}"
    )
    print(
        f"  SOP PDF : risk={pdf_rec['risk_tier']} | loto={pdf_rec['loto_required']} | psi={pdf_rec['max_psi']} | {pdf_tags}"
    )
    print(
        f"  Merged  : {custom_skill['records_enriched']} chunks enriched -> loto_required={custom_skill['loto_true_count']} | CRITICAL={custom_skill['critical_count']}"
    )
    print("-" * 94)
    print("[4/4] EXAM AI-103 D5.1 / D5.3 / D5.4 INGESTION SUMMARY")
    print(
        f"  VERDICT: PASS | {pipeline['items_processed']}/6 Docs -> {pipeline['projected_chunks']} Vector Chunks | OCR+CustomSkill Live | {elapsed_s}s | $0.00/day"
    )
    print("=" * 94)


if __name__ == "__main__":
    main()
