"""Event Grid dispatcher, queue worker and recent-results API."""
from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any

import azure.functions as func
import requests
from azure.core.exceptions import ResourceExistsError
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings
from azure.storage.queue import QueueClient
from opentelemetry import trace

app = func.FunctionApp()
MAX_BYTES = 2 * 1024 * 1024
MAX_REVIEW_CHARS = 10_000
tracer = trace.get_tracer("customer_review_pipeline")

if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor()


def clients() -> tuple[BlobServiceClient, QueueClient]:
    account_url = os.getenv("AZURE_STORAGE_ACCOUNT_URL")
    if account_url:
        credential = DefaultAzureCredential()
        blobs = BlobServiceClient(account_url, credential=credential)
        queue_url = account_url.replace(".blob.", ".queue.")
        queue = QueueClient(account_url=queue_url, queue_name="inference-requests", credential=credential)
    else:
        connection = os.environ["AzureWebJobsStorage"]
        blobs = BlobServiceClient.from_connection_string(connection)
        queue = QueueClient.from_connection_string(connection, "inference-requests")
    try:
        queue.create_queue()
    except ResourceExistsError:
        pass
    return blobs, queue


def reject(blob_name: str, reason: str) -> None:
    blobs, _ = clients()
    original = blobs.get_blob_client("input", blob_name).download_blob().readall()
    blobs.get_blob_client("rejected", blob_name).upload_blob(original, overwrite=True)
    reason_doc = {
        "file": blob_name,
        "reason": reason,
        "time": datetime.now(timezone.utc).isoformat(),
    }
    blobs.get_blob_client("rejected", f"{blob_name}.rejected.json").upload_blob(
        json.dumps(reason_doc),
        overwrite=True,
        content_settings=ContentSettings(content_type="application/json"),
    )
    logging.warning("input_rejected file=%s reason=%s", blob_name, reason)


def validate_review_document(raw: bytes) -> tuple[dict[str, str] | None, str | None]:
    try:
        document = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, "file must contain valid UTF-8 JSON"
    if not isinstance(document, dict) or set(document) != {"review"}:
        return None, 'JSON must contain exactly one field named "review"'
    review = document.get("review")
    if not isinstance(review, str) or not review.strip():
        return None, '"review" must be a non-empty string'
    review = review.strip()
    if len(review) > MAX_REVIEW_CHARS:
        return None, f"review exceeds {MAX_REVIEW_CHARS} characters"
    return {"review": review}, None


@app.event_grid_trigger(arg_name="event")
def dispatcher(event: func.EventGridEvent) -> None:
    payload = event.get_json()
    subject = event.subject or ""
    prefix = "/blobServices/default/containers/input/"
    if not subject.startswith(prefix):
        logging.info("ignored_event subject=%s", subject)
        return
    blob_name = subject[len(prefix) :]
    blobs, queue = clients()
    blob = blobs.get_blob_client("input", blob_name)
    properties = blob.get_blob_properties()
    reason = None
    if not blob_name.lower().endswith(".json"):
        reason = "only .json files are supported"
    elif properties.size > MAX_BYTES:
        reason = f"file exceeds {MAX_BYTES} byte limit"
    else:
        _, reason = validate_review_document(blob.download_blob().readall())
    if reason:
        reject(blob_name, reason)
        return
    message = {
        "blob_name": blob_name,
        "etag": str(properties.etag),
        "size": properties.size,
        "event_time": payload.get("eventTime", datetime.now(timezone.utc).isoformat()),
    }
    queue.send_message(json.dumps(message))
    logging.info("inference_enqueued file=%s etag=%s", blob_name, properties.etag)


def save_metadata(document: dict[str, Any]) -> None:
    endpoint = os.environ["COSMOS_ENDPOINT"]
    key = os.getenv("COSMOS_KEY")
    client = CosmosClient(endpoint, credential=key or DefaultAzureCredential())
    container = client.get_database_client("pipeline").get_container_client("inferences")
    container.upsert_item(document)


@app.queue_trigger(arg_name="message", queue_name="inference-requests", connection="AzureWebJobsStorage")
def worker(message: func.QueueMessage) -> None:
    body = json.loads(message.get_body().decode("utf-8"))
    blobs, _ = clients()
    raw = blobs.get_blob_client("input", body["blob_name"]).download_blob().readall()
    document, reason = validate_review_document(raw)
    if reason or document is None:
        raise ValueError(f"queued file is invalid: {reason}")

    api = os.environ["API_BASE_URL"].rstrip("/")
    model_version = os.getenv("EXPECTED_MODEL_VERSION", "1.0.0")
    started = time.perf_counter()
    with tracer.start_as_current_span("ReviewInference") as span:
        response = requests.post(f"{api}/predict", json=document, timeout=(3, 10))
        response.raise_for_status()
        prediction = response.json()
        duration_ms = round((time.perf_counter() - started) * 1000, 3)
        identity = f"{body['blob_name']}|{body['etag']}"
        review_id = sha256(identity.encode()).hexdigest()
        timestamp = datetime.now(timezone.utc).isoformat()
        result = {
            "id": review_id,
            "fileName": body["blob_name"],
            "timestamp": timestamp,
            "prediction": prediction["prediction"],
            "confidence": prediction["confidence"],
            "positiveProbability": prediction["positive_probability"],
            "modelVersion": prediction.get("model_version", model_version),
            "durationMs": duration_ms,
            "etag": body["etag"],
            "reviewPreview": document["review"][:160],
        }
        span.set_attribute("fileName", body["blob_name"])
        span.set_attribute("duration", duration_ms)
        span.set_attribute("modelVersion", result["modelVersion"])
        span.add_event(
            "InferenceCompleted",
            attributes={"fileName": body["blob_name"], "duration": duration_ms},
        )
        save_metadata(result)
        output_name = f"{review_id}.json"
        blobs.get_blob_client("output", output_name).upload_blob(
            json.dumps(result),
            overwrite=True,
            content_settings=ContentSettings(content_type="application/json"),
        )
    logging.info(
        "Review inference completed",
        extra={
            "microsoft.custom_event.name": "InferenceCompleted",
            "fileName": body["blob_name"],
            "duration": duration_ms,
            "modelVersion": result["modelVersion"],
        },
    )


@app.route(route="api/recent", methods=["GET", "OPTIONS"], auth_level=func.AuthLevel.ANONYMOUS)
def recent(req: func.HttpRequest) -> func.HttpResponse:
    origin = os.getenv("DASHBOARD_ORIGIN", "")
    headers = {"Access-Control-Allow-Origin": origin, "Content-Type": "application/json"}
    if req.method == "OPTIONS":
        headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        headers["Access-Control-Allow-Headers"] = "Content-Type"
        return func.HttpResponse(status_code=204, headers=headers)
    try:
        endpoint = os.environ["COSMOS_ENDPOINT"]
        key = os.getenv("COSMOS_KEY")
        cosmos = CosmosClient(endpoint, credential=key or DefaultAzureCredential())
        container = cosmos.get_database_client("pipeline").get_container_client("inferences")
        items = list(
            container.query_items(
                query="SELECT TOP 20 * FROM c ORDER BY c.timestamp DESC",
                enable_cross_partition_query=True,
            )
        )
        return func.HttpResponse(json.dumps(items), status_code=200, headers=headers)
    except Exception:
        logging.exception("recent_results_failed")
        return func.HttpResponse(
            json.dumps({"error": "results unavailable"}), status_code=503, headers=headers
        )
