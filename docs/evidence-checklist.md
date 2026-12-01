# Project evidence register

Status as of 1 December 2026. **Captured** means a real screenshot or output exists. **Pending** means the account/service activity and evidence have not been completed. Do not represent a pending item as deployed or tested.

| # | Requested evidence | Status | Evidence / next action |
|---|---|---|---|
| 1 | ML model training results | Pending screenshot | Training artifacts are included; add a genuine training run capture. |
| 2 | Model evaluation metrics | Pending screenshot | Committed metrics: accuracy 0.8167, positive F1 0.8203, ROC AUC 0.8899; add a genuine metrics capture. |
| 3 | FastAPI Swagger documentation | Captured locally | [Swagger UI screenshot](screenshots/03_fastapi_swagger.png), local API, 1 Dec 2026. |
| 4 | Successful prediction | Captured locally | [Website screenshot](screenshots/21_live_website.png) shows HTTP-success API prediction, Positive, confidence 0.878399. |
| 5 | Docker image | Pending | Build and capture image tag and size. |
| 6 | GitHub Actions CI success | Pending | Run repository CI and capture green run and published image. |
| 7 | Azure Resource Group | Pending | Create only after approved subscription and region are confirmed. |
| 8 | Blob Storage containers | Pending | Capture input/output/rejected/models containers. |
| 9 | Storage Queue | Pending | Capture inference and poison queues. |
| 10 | Event Grid subscription | Pending | Capture BlobCreated subscription and filter. |
| 11 | Container Apps deployment | Pending | Capture deployed image and healthy revision. |
| 12 | Container Apps scale to zero | Pending | Capture minimum replicas reaching zero after idle. |
| 13 | Azure Functions | Pending | Capture deployed dispatcher/worker and recent executions. |
| 14 | Cosmos DB inference records | Pending | Capture stored metadata record, redact account identifiers as needed. |
| 15 | Dashboard with predictions | Local website captured; Azure dashboard pending | [Website screenshot](screenshots/21_live_website.png) shows a real local prediction and sample rows clearly labelled; capture deployed Blob dashboard separately. |
| 16 | Application Insights | Pending | Capture live telemetry/custom measures. |
| 17 | Alert fired | Pending | Trigger a controlled alert and capture its firing. |
| 18 | Three KQL query results | Pending | Run the three documented queries; capture each result. |
| 19 | GitHub deployment success | Pending | Capture successful OIDC deployment and deployed version check. |
| 20 | Final cost and cleanup evidence | Pending | Add day-15 actual Cost Management export; after defence delete the resource group and capture proof no project resources remain. The $0–$3 value is an estimate, not actual spend. |

## Local API verification

The running website executed `POST /predict` against the local FastAPI service with the sample review “Excellent quality, I love this product and would buy it again.” The response was HTTP 200 with `prediction: Positive`, `confidence: 0.878399`, model version `1.0.0`, and approximately 1.2–1.9 ms inference duration across local runs. The website screenshot records a successful response. This verifies the local API only; it is not evidence of an Azure deployment.

## Live website and deployment guide

`web/index.html` is a responsive model dashboard with held-out metrics, an interactive prediction form, a health indicator, and recent-results placeholders labelled as sample data. `docs/Azure_GitHub_Deployment_Guide.md` describes the GitHub repository/CI/OIDC workflow, Azure region and resource setup, website publication, validation, cost evidence, and cleanup. The screenshot `screenshots/21_live_website.png` is a local preview; the static Azure dashboard must be published and captured separately.

## Cost and cleanup

There is no actual Azure cost evidence because the project resources have not been deployed. Do not enter the assignment's approximate $0–$3 estimate as a bill. Record the actual 15-day Cost Management export and compare it with the $25 ceiling after the live run. No Azure resource group has been created here, so cloud cleanup has not been performed. After the defence, delete the project resource group and capture the empty-resource verification.
