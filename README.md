# Azure event driven customer review sentiment pipeline

## 1. Team members

Module: Distributed Systems and AI, academic year 2026–2027. Team: three students recommended by the brief. Add the actual member names, GitHub owner, integration subscription owner, and chosen Azure region before submission; they are not inferred here.

## 2. Introduction

This project classifies a short customer review as **Positive** or **Negative**. An uploaded JSON file triggers an event driven workflow that validates the review, queues work, calls a small machine learning API, stores the result, and makes it visible on a dashboard.

## 3. Problem statement

Manual review triage does not scale well. This demonstrator shows how a lightweight text classifier can process each incoming review automatically while keeping upload validation, inference, result storage, and monitoring as separate services.

## 4. Objectives

- Train a CPU friendly model smaller than 100 MB on an open dataset smaller than 50 MB.
- Compare Logistic Regression with a simple majority class baseline.
- Package a validated FastAPI endpoint in a multi-stage, non-root Docker image with a health check.
- Process JSON uploads through Event Grid, Azure Storage Queue, and Azure Functions.
- Store outputs in Blob Storage and metadata in Cosmos DB; display recent results in a dashboard.
- Monitor requests, inferences, latency, failures, and alert behavior without exceeding the $25 project ceiling.

## 5. Architecture

```mermaid
flowchart LR
  U[Review JSON upload] --> B[(Blob input)] --> E[Event Grid]
  E --> D[Dispatcher Function]
  D -->|valid review metadata| Q[(Storage Queue)]
  D -->|invalid JSON + reason| R[(Blob rejected)]
  Q --> W[Worker Function] --> API[FastAPI on Container Apps]
  W --> O[(Blob output)]
  W --> C[(Cosmos DB metadata)]
  C --> H[Recent results Function] --> V[Static dashboard]
  API --> M[Application Insights / Log Analytics]
  W --> M
```

## 6. Technology stack

Python 3.12, pandas, scikit-learn TF-IDF and Logistic Regression, FastAPI, Pydantic, Docker, Azure Container Apps, Azure Functions Python v2, Blob Storage, Event Grid, Storage Queue, Cosmos DB, Application Insights, Log Analytics, GitHub Actions, GitHub Container Registry, and GitHub OIDC.

## 7. Dataset and licence

`model/reviews.csv` contains 3,000 short labeled sentences (1,000 each from Amazon, IMDb, and Yelp) from the UCI Sentiment Labelled Sentences dataset. It is below 1 MB. Labels are positive or negative. UCI lists the dataset under Creative Commons Attribution 4.0 International (CC BY 4.0). Cite: Kotzias, D. (2015), [UCI Sentiment Labelled Sentences](https://doi.org/10.24432/C57604), DOI 10.24432/C57604. The source dataset consists of deliberately selected, strongly polarized sentences; it does not represent natural customer-review prevalence. See [model/README.md](model/README.md).

## 8. Data preprocessing

`model/prepare_dataset.py` converts the three tab separated source files into UTF-8 `review,sentiment` CSV. It trims empty text, maps `1` to positive and `0` to negative, and retains all 3,000 labeled rows. Training uses a stratified 80/20 split with seed 42. The vectorizer is fitted only on the training partition.

## 9. Model and training

The model is a scikit-learn `Pipeline` with TF-IDF features (up to 10,000 terms, unigrams and bigrams, English stop words) and Logistic Regression. The model runs on CPU and has no external model service dependency. Rebuild it with:

```powershell
python model/train.py
```

The generated artifact is `model/model-1.0.0.joblib`; the run summary is in `model/metrics.json`.

## 10. Evaluation and baseline comparison

The held-out set contains 600 rows. The committed reproducible run achieved 0.8167 accuracy, 0.8045 positive precision, 0.8367 positive recall, 0.8203 positive F1, and 0.8899 ROC AUC. The most-frequent-class baseline achieved 0.5000 accuracy, 0 positive precision/recall/F1, and 0.5000 ROC AUC. The balanced test set explains the baseline accuracy. These measurements do not establish performance on live customer populations or other review domains. Re-running the pinned training script is the source of truth for reported metrics.

## 11. Model version

Model version `1.0.0`; API version `1.0.0`. The serialized artifact is approximately 450 KB, well below the 100 MB limit. Inference is designed for CPU and the API returns measured latency; capture a live timing screenshot on the target machine before making a sub-second performance claim.

## 12. FastAPI endpoints

- `GET /health`: readiness and model load duration.
- `GET /version`: API and model versions.
- `POST /predict`: `{"review":"This product is excellent"}`; returns prediction, confidence, positive probability, model version, and latency.
- `GET /metrics`: local inference count and average latency.
- `GET /docs`: interactive Swagger UI.

The request rejects missing, blank, oversized, or extra fields. Run locally with `uvicorn api.app:app --reload --port 8000` after installing the pinned requirements and training the model.

## 13. Docker implementation

`api/Dockerfile` uses two `python:3.12-slim` stages, copies only runtime dependencies and the model, runs as UID 10001, and probes `/health`. Build and run:

```powershell
docker build -f api/Dockerfile -t sentiment-api:1.0.0 .
docker run --rm -p 8000:8000 sentiment-api:1.0.0
```

The assignment limit is 500 MB; capture the built image size and verify it locally.

## 14. Azure infrastructure

The deployment plan uses one team approved region and resource group; Standard LRS Storage with `input`, `output`, `rejected`, and `models` containers plus `inference-requests`; a workspace-based Application Insights resource and capped Log Analytics workspace; a 0.25 vCPU / 0.5 GiB Container App with 0–2 replicas; one Python 3.12 Flex Consumption Function App; and a Cosmos DB database/container at 400 RU/s. Check subscription policy, service availability, and Cosmos capacity before provisioning. Real resources and region are not yet reported as deployed.

## 15. Event driven pipeline

Upload a `.json` file such as `{"review":"Excellent product, very happy with the quality"}` to the `input` container. Event Grid notifies the dispatcher. It checks extension, size (2 MB maximum), UTF-8 JSON, exact `review` schema, non-empty text, and 10,000-character limit. Invalid files and reason records go to `rejected/`; valid files enqueue the blob name, ETag, size, and event time. The worker reads the review, calls `/predict`, and writes an idempotent output object and Cosmos record. After five failed dequeues, Azure Functions routes the message to `inference-requests-poison`.

## 16. Database and dashboard

Cosmos DB stores metadata partitioned by `fileName`; output JSON is saved to Blob Storage. The static website polls the anonymous, read-only `/api/recent` endpoint every 30 seconds and displays review excerpts, Positive/Negative counts, confidence, model version, and timestamp. Configure CORS to the exact `$web` origin. Do not expose Cosmos credentials in the dashboard.

## 17. Monitoring and KQL

The API and Functions use Application Insights OpenTelemetry instrumentation. The API records `inferences_total` and `model_latency_ms`; the worker emits an `InferenceCompleted` custom event containing `fileName` and `duration` (never the full review text). Set the Log Analytics daily cap to 0.2 GB and validate actual table names after deployment.

```kusto
requests
| where timestamp > ago(24h)
| summarize TotalInferences=count() by bin(timestamp, 1h)
| order by timestamp asc
```

```kusto
customEvents
| where name == "InferenceCompleted"
| extend Duration=todouble(customDimensions["duration"])
| project timestamp, FileName=tostring(customDimensions["fileName"]), Duration
| order by Duration desc
| take 5
```

```kusto
requests
| summarize Total=count() by resultCode
| order by Total desc
```

These are starter queries; confirm the exporter schema and capture real results. Configure an alert for high failure rate or slow responses and document a controlled firing test.

## 18. CI/CD and security

`.github/workflows/ci.yml` installs pinned dependencies, retrains, runs Ruff and API tests, and builds the image. On successful `main` pushes it publishes version and commit tags to GHCR. `.github/workflows/deploy.yml` uses GitHub OIDC and a user-assigned managed identity to update the Container App and deploy Functions. GitHub secrets should contain only the client, tenant, and subscription IDs; no Azure password or Storage/Cosmos key belongs in Git. Federated credential subject, GitHub environment, resource-group scope, and data-plane roles must match the team setup.

## 19. Deployment instructions

Follow the detailed [Azure and GitHub deployment guide](docs/Azure_GitHub_Deployment_Guide.md) together with [infra/deploy.md](infra/deploy.md). First use Azure Cloud Shell or Azure CLI to inspect the signed-in subscription, allowed regions, Flex Consumption availability, and Cosmos capacity. Do not create resources until the team has selected a permitted region. Provision Cosmos before the remaining services, publish the image, assign managed identity roles, configure app settings, deploy Functions, create the Event Grid filter, publish the static dashboard, then test valid, invalid, retry, and poison scenarios. Store environment-specific values in local settings or the portal, never in the repo.

## 20. Student subscription constraints

The project ceiling is $25, with an indicative short-demo estimate near $0–$3 rather than a guarantee. Confirm service policy and regional quota; Cosmos DB and identity role assignments can be restricted in student tenants. Keep the Container App minimum at zero, cap Log Analytics ingestion, tag resources, set budget alerts at 20%, 50%, and 80% of $25, and check Cost Management. Delete the project resource group only after the demonstration and evidence capture.

## 21. Cost report

See [docs/cost-report.md](docs/cost-report.md). The estimate is planning information only. Actual day-15 cost, comparison explanation, Azure Cost Management screenshot, and cleanup proof must be added from the team subscription; they are not fabricated in this starter.

## 22. Screenshots and testing evidence

Run the API checks with `python -m pytest api/tests` and lint with `ruff check model api functions`. The local [Review Lens dashboard](web/index.html) is captured in `docs/screenshots/21_live_website.png`; its prediction uses the local model API and sample rows are clearly labelled. The project has not yet been verified in the team Azure account. Use [docs/evidence-checklist.md](docs/evidence-checklist.md) and add genuine screenshots under `docs/screenshots/`: model metrics, Swagger/prediction, image size, GitHub CI, resource group, Storage, Event Grid, Container Apps and scale-to-zero, Functions, Cosmos, deployed dashboard, Application Insights, alert, KQL, OIDC deployment, and final cost/cleanup. Do not substitute mock screenshots for live evidence.

## Local website preview

Install the API dependencies from `api/requirements.txt` and `model/requirements.txt`, then start the API and static site in two terminals from the project root:

```bash
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000
python -m http.server 8001 --bind 127.0.0.1 --directory web
```

Open `http://127.0.0.1:8001`. The prediction form calls the local API at `http://127.0.0.1:8000`; `api.app` allows the local preview origins by default. For Azure publication, set `web/config.js` to the deployed Container App URL and configure `CORS_ORIGINS` to the exact Blob static website origin as described in the deployment guide.

## Repository layout

- `model/`: source CSV, UCI attribution, dataset conversion, training, metrics, and model artifact.
- `api/`: FastAPI service, Dockerfile, and API checks.
- `functions/`: Event Grid dispatcher, queue worker, and recent-results route.
- `web/`: static dashboard.
- `infra/`: bootstrap and deployment runbook.
- `docs/`: architecture, report, presentation, cost, evidence, and operations.
- `.github/workflows/`: continuous integration, package publishing, and OIDC deployment.

## Project limits and submission notes

The local source, model, and documentation can be completed without Azure credentials. Real region choice, deployment, account-level permissions, alert firing, costs, team contribution log, 20 evidence screenshots, and a live end-to-end demo need the team accounts. Record actual names and hours; do not copy the example schedule as if it were completed work. Before defence, prepare answers to the oral-defence questions in the supplied project guide. After defence, remove all project resources and capture cleanup proof.
