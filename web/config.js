// Local preview defaults to the FastAPI service on port 8000.
// Before Azure publication, set this to the Container App HTTPS URL and replace
// the corresponding CORS_ORIGINS value with the exact static website origin.
window.PIPELINE_CONFIG = { apiBaseUrl: "http://127.0.0.1:8000" };
