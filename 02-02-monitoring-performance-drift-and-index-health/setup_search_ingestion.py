"""Meridian FieldOps AI — Keyless Azure AI Search Ingestion Pipeline Setup.

Exam AI-103 Objective D1.11:
  Creates a Managed-Identity Blob data source, search index, and indexer
  configured with max_failed_items=-1 so healthy SOP documents index cleanly
  while malformed files surface explicit document-level errors in Execution History.
"""

from __future__ import annotations

import os
import subprocess
import time

from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    FieldMapping,
    FieldMappingFunction,
    IndexingParameters,
    IndexingParametersConfiguration,
    SearchableField,
    SearchFieldDataType,
    SearchIndex,
    SearchIndexer,
    SearchIndexerDataContainer,
    SearchIndexerDataSourceConnection,
    SimpleField,
)
from dotenv import load_dotenv


def main() -> None:
    load_dotenv(".env")
    rg = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
    storage_name = os.environ.get("AZURE_STORAGE_ACCOUNT", "stmeridianai2rnjgv")
    search_ep = os.environ["AZURE_SEARCH_ENDPOINT"]
    index_name = os.environ.get("AZURE_SEARCH_INDEX_NAME", "idx-meridian-sops")
    indexer_name = os.environ.get("AZURE_SEARCH_INDEXER_NAME", "ixr-meridian-sops")

    st_id = subprocess.check_output(
        ["az", "storage", "account", "show", "-g", rg, "-n", storage_name, "--query", "id", "-o", "tsv"],
        text=True,
    ).strip()

    cred = DefaultAzureCredential()
    index_client = SearchIndexClient(endpoint=search_ep, credential=cred)
    indexer_client = SearchIndexerClient(endpoint=search_ep, credential=cred)

    index = SearchIndex(
        name=index_name,
        fields=[
            SimpleField(name="id", type=SearchFieldDataType.String, key=True, filterable=True),
            SearchableField(name="metadata_storage_name", type=SearchFieldDataType.String, filterable=True, sortable=True),
            SearchableField(name="content", type=SearchFieldDataType.String),
            SimpleField(name="metadata_storage_size", type=SearchFieldDataType.Int64, filterable=True, sortable=True),
        ],
    )
    index_client.create_or_update_index(index)

    data_source = SearchIndexerDataSourceConnection(
        name="ds-meridian-sops",
        type="azureblob",
        connection_string=f"ResourceId={st_id};",
        container=SearchIndexerDataContainer(name="fieldops-sops"),
    )
    indexer_client.create_or_update_data_source_connection(data_source)

    indexer = SearchIndexer(
        name=indexer_name,
        data_source_name="ds-meridian-sops",
        target_index_name=index_name,
        field_mappings=[
            FieldMapping(
                source_field_name="metadata_storage_path",
                target_field_name="id",
                mapping_function=FieldMappingFunction(name="base64Encode"),
            )
        ],
        parameters=IndexingParameters(
            max_failed_items=-1,
            max_failed_items_per_batch=-1,
            configuration=IndexingParametersConfiguration(
                parsing_mode="default",
                fail_on_unsupported_content_type=True,
                fail_on_unprocessable_document=True,
            ),
        ),
    )
    indexer_client.create_or_update_indexer(indexer)
    print(f"Created keyless pipeline: ds-meridian-sops -> {indexer_name} -> {index_name}")

    for _ in range(20):
        st = indexer_client.get_indexer_status(indexer_name)
        last = st.last_result
        if last and str(last.status).lower() not in ("inprogress", "none"):
            print(f"Status: {last.status} | Processed: {last.item_count} | Failed: {last.failed_item_count}")
            break
        time.sleep(3)


if __name__ == "__main__":
    main()
