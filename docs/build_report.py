"""Build the 15-page report for the customer-review sentiment pipeline."""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "Event_Driven_ML_Pipeline_Report.docx"
METRICS = json.loads((ROOT / "model" / "metrics.json").read_text(encoding="utf-8"))
MODEL = METRICS["metrics"]["logistic_regression"]
BASELINE = METRICS["metrics"]["majority_baseline"]

PAGES = [
    (
        "Executive summary",
        [
            "This report explains the design and implementation of a low-cost event-driven machine-learning pipeline for customer-review sentiment. The system accepts a JSON review, validates it, queues it, classifies it as Positive or Negative, stores the result, and makes recent results available to a web dashboard.",
            "The model uses a small UCI review dataset and a scikit-learn TF-IDF plus Logistic Regression pipeline. On the fixed 600-review test set it achieved accuracy {accuracy:.4f}, positive-class F1 {f1_positive:.4f}, and ROC AUC {roc_auc:.4f}. The majority-class baseline scored {base_accuracy:.4f} accuracy and {base_f1:.4f} positive F1. The serialized model is {artifact_kb:.1f} KB. These measurements are repeatable for the committed data and pinned software; they do not prove accuracy on a live customer population.".format(
                **MODEL,
                base_accuracy=BASELINE["accuracy"],
                base_f1=BASELINE["f1_positive"],
                artifact_kb=METRICS["artifact_bytes"] / 1024,
            ),
            "The repository now follows the guide's text-review and JSON-file workflow. Source code, training data, model, API, Functions, dashboard, CI templates, report, deck, and narration are present. Deployment to a team Azure subscription, live monitoring evidence, actual day-15 cost, team time log, and live end-to-end video remain account- and team-specific work. No cloud run is represented as completed.",
        ],
    ),
    (
        "Requirements and completion status",
        [
            "The grading brief weights the ML API and event pipeline most heavily, followed by persistence and dashboard, observability, CI/CD and security, student-account costs, and submission quality. The project structure maps to those requirements: model/, api/, functions/, web/, infra/, docs/, and .github/workflows/.",
            "The software implements the core path: Blob upload, Event Grid notification, JSON validation, queue dispatch, worker inference, Blob and Cosmos persistence, recent-results API, and static dashboard. The source also defines health/version/predict/metrics endpoints, OIDC deployment configuration, log queries, and operating guidance.",
            "A rubric item is not complete solely because configuration exists. Live evidence still needs the team's permitted region and integration subscription: successful CI and deployment, storage resources, scale-to-zero, successful and rejected uploads, retry and poison queue, Cosmos record, dashboard result, custom metrics, KQL outputs, fired alert, actual cost, cleanup, and a real time log. See the submission checklist for the individual evidence items.",
        ],
    ),
    (
        "Problem, objectives, and scope",
        [
            "Manual review triage is difficult to scale. This educational system demonstrates how a compact text classifier can process each short review automatically while isolating event detection, asynchronous work, inference, persistence, and presentation.",
            "The objectives are to train a CPU-friendly model under 100 MB using an open dataset under 50 MB; compare it with a naive baseline; serve it behind FastAPI and Docker; connect upload events to an Azure Functions queue worker; persist results in Blob Storage and Cosmos DB; display recent results; and add monitoring, CI/CD, and cost controls.",
            "The scope is a binary classification demonstrator, not a product-quality moderation or customer-support system. It does not interpret sarcasm reliably, estimate real-world class prevalence, explain causal factors, or replace human review. Review content is kept out of telemetry and appears only as a short dashboard excerpt.",
        ],
    ),
    (
        "Dataset and licence",
        [
            "The data is the UCI Sentiment Labelled Sentences dataset. Its 3,000 short sentences are split evenly across Amazon, IMDb, and Yelp sources, with 1,000 examples per source. UCI provides binary labels: score 1 for positive and score 0 for negative. The project converts the source text files into model/reviews.csv with review and sentiment columns. The CSV is approximately 229 KB, well below the 50 MB brief limit.",
            "UCI lists the dataset under Creative Commons Attribution 4.0 International (CC BY 4.0). Citation: Kotzias, D. (2015). Sentiment Labelled Sentences [Dataset]. UCI Machine Learning Repository. DOI: 10.24432/C57604. Source: https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences.",
            "The original examples were selected to have clear positive or negative connotations. The class balance and short, strongly polarized sentences make a useful classroom example but do not represent naturally occurring customer-review proportions. This dataset limitation is central to the interpretation of evaluation results.",
        ],
    ),
    (
        "Data preparation and model training",
        [
            "The dataset conversion script reads the official UCI archive and maps its tab-separated source files into UTF-8 CSV. The training code removes missing or blank reviews, normalizes labels to positive/negative, and uses a stratified 80/20 split with seed 42. The held-out test set contains 600 reviews and the training set contains 2,400.",
            "The classifier is a scikit-learn Pipeline: TfidfVectorizer with up to 10,000 features, unigrams and bigrams, and English stop words, followed by LogisticRegression with a fixed seed and 1,000 iteration limit. Fitting the vectorizer inside the Pipeline prevents vocabulary leakage from the test split.",
            "A DummyClassifier using the most frequent training class provides the baseline. The training script exports a versioned joblib package and metrics.json. The generated artifact is about 450 KB. A small sparse text model is suitable for a CPU-only service; actual API inference duration should still be captured from the target environment before asserting a guaranteed sub-second limit.",
        ],
    ),
    (
        "Evaluation and interpretation",
        [
            "On the fixed test partition, Logistic Regression achieved accuracy {accuracy:.4f}, positive-class precision {precision_positive:.4f}, positive-class recall {recall_positive:.4f}, positive-class F1 {f1_positive:.4f}, and ROC AUC {roc_auc:.4f}. The most-frequent-class baseline achieved accuracy {base_accuracy:.4f}, positive-class precision {base_precision:.4f}, recall {base_recall:.4f}, F1 {base_f1:.4f}, and ROC AUC {base_auc:.4f}.".format(
                **MODEL,
                base_accuracy=BASELINE["accuracy"],
                base_precision=BASELINE["precision_positive"],
                base_recall=BASELINE["recall_positive"],
                base_f1=BASELINE["f1_positive"],
                base_auc=BASELINE["roc_auc"],
            ),
            "The baseline has 0.50 accuracy because the held-out set is balanced. It predicts one class, which gives zero positive precision/recall/F1 in this run and chance-level AUC. The trained model improves all reported metrics. Accuracy alone is insufficient, so precision, recall, F1, and ROC AUC are included.",
            "These scores should be read as a reproducible measurement on a small, selected benchmark. A real review stream can differ in topic, spelling, length, class ratio, and language. Before production use, evaluation should include a domain-specific holdout, class-specific error review, drift checks, and human oversight.",
        ],
    ),
    (
        "System architecture",
        [
            "A user uploads a JSON file to the input Blob container. Event Grid reports a BlobCreated event to the dispatcher Function. The dispatcher reads the canonical blob and validates it, then sends a compact reference message to the Storage Queue. The queue decouples upload traffic from inference and supplies retry behavior.",
            "The worker Function reads the review and calls the HTTPS FastAPI service on Azure Container Apps. The result is written as JSON to the output container and metadata is upserted into Cosmos DB. The recent-results Function returns the latest records to a static dashboard hosted in the storage account's $web container.",
            "Application Insights and Log Analytics receive request, trace, and custom metric telemetry from API and Functions. GitHub Actions trains, checks, and publishes the API image. GitHub OIDC authenticates deployment without a repository-held Azure password. The complete event contract is shown in docs/architecture.md.",
        ],
    ),
    (
        "API and container",
        [
            "The API exposes GET /health for readiness and model load duration, GET /version for API and model versions, POST /predict for sentiment, and GET /metrics for process-local call count and mean latency. Swagger UI is available at /docs. The JSON request body contains a non-empty review string, limited to 10,000 characters, and rejects extra fields.",
            "The prediction response includes Positive or Negative, the selected-class confidence, positive probability, model version, and measured latency. Confidence is the estimated probability for the returned class, not a guarantee of correctness or a calibrated risk score.",
            "The Dockerfile uses a python:3.12-slim dependency stage and runtime stage, a non-root UID, port 8000, and a /health check. The model is copied into the runtime image. The image must be built and measured locally or in CI to prove compliance with the 500 MB assignment limit. Container Apps is configured for 0.25 vCPU, 0.5 GiB, and 0–2 replicas; zero minimum replicas reduces idle use but can add cold-start time.",
        ],
    ),
    (
        "Event validation and resilience",
        [
            "The dispatcher accepts JSON files up to 2 MB. It validates UTF-8 decoding, JSON syntax, an exact one-field review schema, a non-empty string, and a 10,000-character limit. Unsupported file extensions and invalid inputs are copied to rejected/ with a companion JSON reason and timestamp. No prediction is generated for invalid uploads.",
            "Valid queue messages contain the blob name, ETag, size, and event time rather than review content. The worker re-reads the original blob before inference. Its stable result identity is derived from blob name and ETag, so repeated delivery of the same version overwrites the same output and Cosmos item. A changed ETag creates a new result.",
            "HTTP, storage, and Cosmos failures should be raised so the queue trigger retries. host.json sets five maximum dequeues and a visibility timeout; repeated failure is routed to inference-requests-poison. The team must deliberately test this path in Azure, verify the poison message, document the cause, and capture evidence. The code being present does not prove that the configured host behaves correctly in the live account.",
        ],
    ),
    (
        "Persistence and dashboard",
        [
            "Each output JSON record contains a stable ID, source filename, UTC timestamp, prediction, confidence, positive probability, model version, duration, ETag, and short review preview. Cosmos DB stores the same metadata in the inferences container partitioned by fileName. The target database is 400 RU/s under the eligible Free Tier; verify account availability and actual throughput before deployment.",
            "The static site polls the recent-results endpoint every 30 seconds. It shows the review excerpt, sentiment, confidence, model version, timestamp, and counts by class. The dashboard reads only the Function endpoint; Cosmos credentials never go into client-side JavaScript. Configure CORS to the exact static website origin and verify the endpoint anonymously exposes only the intended recent fields.",
            "The current query returns the most recent records across partitions. Confirm its ordering and cost under the chosen Cosmos account. If the student subscription cannot provision Cosmos in any allowed region, document the professor-approved Table Storage fallback before changing the implementation.",
            "The website screenshot on this page is a local preview. It shows benchmark metrics, clearly labelled sample rows, local API health, and a real local prediction; it is not an Azure dashboard capture. The detailed GitHub and Azure deployment sequence is in docs/Azure_GitHub_Deployment_Guide.md.",
        ],
    ),
    (
        "Observability and alerting",
        [
            "The design provisions one workspace-based Application Insights resource and an explicit Log Analytics workspace capped at 0.2 GB per day. The API emits an inference counter and latency histogram. The worker emits an InferenceCompleted event with filename and duration properties but excludes review text. These support workload volume and slow-file analysis.",
            "The README provides three starter KQL queries for hourly request volume, the five slowest files, and HTTP result codes. Application Insights exporter schemas can differ, so execute them in the actual workspace, adjust the fields if needed, and retain screenshots showing live results. Create a low-volume alert for high failure rate or p95 latency, trigger it in a controlled test, and record the firing evidence.",
            "No live Azure telemetry, fired alert, or query results are included. The daily cap, sampling, and short demonstration plan reduce cost, but they do not make spend automatically zero. Protect sensitive review content and avoid high-cardinality dimensions in metrics.",
        ],
    ),
    (
        "CI/CD and identity security",
        [
            "The CI workflow installs pinned dependencies, retrains the model, runs Ruff and API checks, and builds the image. A successful main-branch run publishes both a semantic version tag and a commit SHA tag to GHCR. The deployment workflow authenticates with an OIDC token, updates the Container App image, deploys the Functions package, and verifies the API version.",
            "The user-assigned managed identity is trusted by a federated credential whose subject must match the GitHub repository and production environment exactly. It receives Contributor only at the project resource group. The Function App uses managed identity for Blob, Queue, and Cosmos data access. The subscription owner applies data-plane roles because the CI identity should not receive role-assignment permissions.",
            "Deployment sequence: connect the project to the intended GitHub repository and push main; confirm green CI and GHCR publication; sign into the approved Azure subscription, verify region and service quotas, then run infra/bootstrap.sh; create the API Container App and finish Function, Storage, Cosmos, Event Grid, and role configuration; set the production GitHub environment, OIDC secrets and variables; run the deploy workflow; verify /health, /version, website prediction, and event-to-dashboard behavior. GitHub secrets contain only client, tenant, and subscription IDs; no Azure password or data key belongs in Git. The detailed commands and checks are in docs/Azure_GitHub_Deployment_Guide.md; none of these account steps is claimed complete yet.",
        ],
    ),
    (
        "Cost and student subscription controls",
        [
            "The project budget ceiling is $25. The professor's approximate $0–$3 value is an initial planning estimate for a short demonstration, not an observed bill. Free grants, region, account eligibility, ingestion volume, alert evaluation, and use duration affect real cost. Container Apps at zero replicas, low traffic, limited Storage operations, and a 0.2 GB/day Log Analytics cap are intended to keep use small.",
            "Before creation, inspect the integration subscription's policy allowed regions and available Flex Consumption locations. Verify Container Apps and Cosmos service availability in a common permitted region, and create Cosmos early because capacity constraints can block it. Configure budget alerts at 20%, 50%, and 80% of $25; tag all project resources and review Cost Management daily during the demonstration period.",
            "On day 15, export actual costs filtered by the project tag, compare them with the initial estimate, and explain any difference. Keep the Azure Cost Management screenshot and currency/date range with the submission. Do not claim actual spend until that evidence exists.",
        ],
    ),
    (
        "Verification, risks, and acceptance gates",
        [
            "Local acceptance: train from the committed CSV, confirm model artifact under 100 MB, call health/version/predict, verify sample predictions and invalid-body handling, run API checks, lint, and build the Docker image. Measure average CPU inference latency and image size. CI should reproduce the committed metric values from the same data and dependency versions.",
            "Azure acceptance: verify the approved region and service resources; connect BlobCreated events to the dispatcher; upload one valid JSON and one malformed/unsupported file; verify queueing, inference, output blob, Cosmos record, dashboard update, retry and poison queue; observe scale-to-zero; confirm the two custom measures, three KQL outputs, and alert firing; then record the OIDC deployment and cost evidence.",
            "Risks include denied regional policy, Cosmos quota, Function plan restrictions, identity misconfiguration, queue trigger mistakes, cold start, Cosmos query cost, and telemetry schema mismatch. Mitigations are region checks, early Cosmos validation, least-privilege owner-applied roles, bounded queue retries, daily telemetry cap, and actual end-to-end testing. After the defence and evidence capture, delete the project resource group and prove no project resources remain.",
        ],
    ),
    (
        "Submission package and oral defence",
        [
            "The submission package includes the project README, source code, UCI dataset and attribution, trained model and metrics, API and Functions, Dockerfile, dashboard, deployment workflows, architecture and runbooks, cost estimate, report, presentation, five-minute narrated walkthrough, and evidence checklist. The walkthrough is an explanatory slide video; it does not claim to show live Azure actions. The professor's requested live demonstration should be recorded by the team after deployment and must stay at or under five minutes.",
            "The guide asks for screenshots of model training and metrics; Swagger and a successful prediction; Docker image size; GitHub CI; Azure resource group, containers, queue, and Event Grid; Container App and scale-to-zero; Functions; Cosmos records; dashboard; Application Insights; fired alert; three KQL results; OIDC deployment; and final cost/cleanup. Save genuine captures in docs/screenshots/ and link them in the README.",
            "Follow docs/Azure_GitHub_Deployment_Guide.md for account preparation, region checks, Azure bootstrap, GitHub OIDC settings, website publication, verification, cost evidence, and cleanup. For the oral defence, each member should explain event-driven architecture, Event Grid versus Queue, Functions, poison handling, idempotency, TF-IDF, Logistic Regression, FastAPI, Docker, Container Apps scale-to-zero, Cosmos DB, Application Insights, CI/CD, OIDC, secret handling, and cost controls. Add actual names and working hours to the team time log; do not infer another member's contribution.",
        ],
    ),
]


def shade(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    element = OxmlElement("w:shd")
    element.set(qn("w:fill"), fill)
    properties.append(element)


def main() -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.68)
    section.left_margin = Inches(0.82)
    section.right_margin = Inches(0.82)
    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(35, 51, 66)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.08
    for name, size in (("Title", 28), ("Heading 1", 20), ("Heading 2", 14)):
        style = doc.styles[name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(20, 37, 54)
    header = section.header.paragraphs[0]
    header.text = "DISTRIBUTED SYSTEMS AND AI  |  EVENT-DRIVEN ML PIPELINE"
    header.style = "Caption"
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Project report  •  2026–2027  •  ")
    page_number = OxmlElement("w:fldSimple")
    page_number.set(qn("w:instr"), "PAGE")
    footer._p.append(page_number)

    for index, (heading, paragraphs) in enumerate(PAGES):
        if index:
            doc.add_page_break()
        if index == 0:
            title = doc.add_paragraph(style="Title")
            title.add_run("Event driven customer review sentiment pipeline")
            subtitle = doc.add_paragraph()
            subtitle.paragraph_format.space_after = Pt(18)
            run = subtitle.add_run("Project analysis and implementation report")
            run.bold = True
            run.font.size = Pt(15)
            meta = doc.add_paragraph("Module: Distributed Systems and AI  |  Academic year: 2026–2027")
            meta.paragraph_format.space_after = Pt(20)
        doc.add_heading(heading, level=1)
        for paragraph_text in paragraphs:
            paragraph = doc.add_paragraph(paragraph_text)
            paragraph.paragraph_format.keep_together = True
        screenshot_name = {
            "API and container": "03_fastapi_swagger.png",
            "Persistence and dashboard": "21_live_website.png",
        }.get(heading)
        if screenshot_name:
            screenshot = ROOT / "docs" / "screenshots" / screenshot_name
            if screenshot.exists():
                description = (
                    "Evidence captured from the running local FastAPI Swagger UI (1 December 2026)."
                    if screenshot_name == "03_fastapi_swagger.png"
                    else "Local Review Lens website with model metrics and a successful live local API prediction. The recent prediction rows are labelled sample data."
                )
                caption = doc.add_paragraph(description)
                caption.paragraph_format.keep_with_next = True
                caption.runs[0].italic = True
                doc.add_picture(str(screenshot), width=Inches(6.1 if screenshot_name == "21_live_website.png" else 5.8))
    doc.core_properties.title = "Event driven customer review sentiment pipeline"
    doc.core_properties.subject = "15-page project analysis and implementation report"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"Created {OUT} with {len(PAGES)} planned pages")


if __name__ == "__main__":
    main()
