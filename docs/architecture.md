# Architecture and event contracts

```mermaid
flowchart LR
  U[review001.json] --> B[(Blob input)] --> E[Event Grid]
  E --> D[dispatcher Function]
  D -->|valid blob reference| Q[(inference-requests)]
  D -->|invalid JSON + reason| R[(Blob rejected)]
  Q --> W[worker Function]
  W -->|POST /predict| API[FastAPI Container App]
  W --> O[(Blob output JSON)]
  W --> C[(Cosmos DB inferences)]
  C --> H[GET /api/recent]
  H --> V[Static dashboard]
  API --> M[Application Insights / Log Analytics]
  W --> M
```

## Input contract

The monitored input container accepts `.json` files no larger than 2 MiB. UTF-8 JSON must contain exactly one property, `review`, whose value is a non-blank string of at most 10,000 characters. Invalid extension, size, encoding, JSON, or schema is copied to `rejected/`; a sibling `.rejected.json` file records the reason and UTC time. Review text is never written to application logs.

The queue message contains `blob_name`, `etag`, `size`, and `event_time`. Event Grid filters on the `input/` blob prefix and BlobCreated events. This separates notification from potentially slower model processing.

## Result and idempotency

The worker's stable result ID is SHA-256 of `blob_name|etag`. Redelivery of the same blob version upserts the same Cosmos record and output object; replacing a blob changes its ETag and therefore creates a new result. Output JSON and Cosmos metadata contain prediction, confidence, positive probability, model version, duration, time, source file, and a short review preview for the dashboard. The preview is not sent to telemetry. After five failed dequeues, the Functions queue extension moves the message to `inference-requests-poison`.

## Identity and scaling

The API is stateless and targets Container Apps at 0–2 replicas. Functions access Storage and Cosmos with managed identity in Azure. For local development, `local.settings.json` can use Azurite and a local Cosmos emulator or a team-approved test endpoint. Keep local secrets untracked.
