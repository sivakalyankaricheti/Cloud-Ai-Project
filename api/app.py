"""FastAPI inference service for the customer-review sentiment model."""
from __future__ import annotations

import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from typing import Any

import joblib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry import metrics
from pydantic import BaseModel, ConfigDict, Field, field_validator

MODEL_VERSION = os.getenv("MODEL_VERSION", "1.0.0")
MODEL_PATH = Path(
    os.getenv("MODEL_PATH", str(Path(__file__).resolve().parents[1] / "model" / "model-1.0.0.joblib"))
)
model_package: dict[str, Any] | None = None
loaded_seconds = 0.0
calls = 0
latency_total = 0.0
lock = Lock()


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review: str = Field(min_length=1, max_length=10_000)

    @field_validator("review")
    @classmethod
    def review_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("review must contain non-whitespace text")
        return value


@asynccontextmanager
async def lifespan(_: FastAPI):
    global model_package, loaded_seconds
    before = time.perf_counter()
    model_package = joblib.load(MODEL_PATH)
    loaded_seconds = time.perf_counter() - before
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor

        if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
            configure_azure_monitor()
    except ImportError:
        pass
    yield


app = FastAPI(title="Customer Review Sentiment API", version="1.0.0", lifespan=lifespan)
allowed_origins = [
    value.strip()
    for value in os.getenv(
        "CORS_ORIGINS", "http://127.0.0.1:8001,http://localhost:8001"
    ).split(",")
    if value.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
meter = metrics.get_meter("customer_review_sentiment")
inference_counter = meter.create_counter("inferences_total", description="Successful sentiment predictions")
latency_histogram = meter.create_histogram(
    "model_latency_ms", unit="ms", description="Sentiment model inference latency"
)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok" if model_package else "loading", "model_loading_seconds": round(loaded_seconds, 6)}


@app.get("/version")
def version() -> dict[str, str]:
    return {"api_version": "1.0.0", "model_version": MODEL_VERSION}


@app.post("/predict")
def predict(request: ReviewRequest) -> dict[str, Any]:
    global calls, latency_total
    if model_package is None:
        raise RuntimeError("Model has not loaded")
    before = time.perf_counter()
    estimator = model_package["model"]
    prediction = int(estimator.predict([request.review])[0])
    probabilities = estimator.predict_proba([request.review])[0]
    duration = time.perf_counter() - before
    positive_probability = float(probabilities[list(estimator.classes_).index(1)])
    label = "Positive" if prediction == 1 else "Negative"
    confidence = positive_probability if prediction == 1 else 1 - positive_probability
    with lock:
        calls += 1
        latency_total += duration
    attributes = {"model_version": MODEL_VERSION}
    inference_counter.add(1, attributes)
    latency_histogram.record(duration * 1000, attributes)
    return {
        "prediction": label,
        "confidence": round(float(confidence), 6),
        "positive_probability": round(positive_probability, 6),
        "model_version": MODEL_VERSION,
        "latency": round(duration, 6),
        "duration_ms": round(duration * 1000, 3),
    }


@app.get("/metrics")
def metrics_endpoint() -> dict[str, float | int]:
    with lock:
        return {
            "inference_calls": calls,
            "average_latency_ms": round((latency_total / calls * 1000) if calls else 0, 3),
        }
