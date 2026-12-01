# Deployment runbook

## Before provisioning

Use the integration subscription selected by the team. In Azure Cloud Shell, inspect the subscription's allowed locations and Flex Consumption locations, then select one region present in both lists and supporting Container Apps and Cosmos DB. Record the exact checks and region in `docs/time-log.md`. Provision Cosmos DB before other paid resources; if its region has no capacity, try another policy-allowed region. The school tenant may prevent app registration or directory reads, so use the user-assigned managed identity and object IDs as described in the supplied assignment.

## Resource plan

Provision one resource group, one Standard LRS storage account, `input`, `output`, `rejected`, and `models` containers, the `inference-requests` queue, blob static website, one workspace-based Application Insights resource, a capped Log Analytics workspace, one Container Apps environment, one Container App at 0-2 replicas, one Python 3.12 Flex Consumption Function App, Cosmos DB Free Tier with one 400 RU/s database and `/fileName` partition key, and one user-assigned identity for GitHub OIDC. Keep all resources in the same allowed region where possible.

## GitHub OIDC

Create a federated credential for `repo:OWNER/REPOSITORY:environment:production`, set issuer `https://token.actions.githubusercontent.com` and audience `api://AzureADTokenExchange`, and grant Contributor only on the project resource group. Configure `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, and `AZURE_SUBSCRIPTION_ID` as GitHub Actions secrets. Set `AZURE_RESOURCE_GROUP`, `CONTAINER_APP_NAME`, and `FUNCTION_APP_NAME` as repository variables. Public repository environments can use a required reviewer. For private repositories without environment protection, use the branch subject and manual `workflow_dispatch` workflow as the assignment requires; change the federated subject to match exactly.

## First deployment order

1. Train the model and publish the image using CI.
   After the first publish, either make the GHCR package public so Container Apps can pull anonymously, or configure a read-only GHCR credential as a Container Apps secret and reference it on the app. Do not put a registry token in the repository.
2. Create the foundation resources and managed identity role assignments as the subscription owner.
3. Deploy the Function App package and configure app settings. Set `AzureWebJobsStorage__accountName` to the storage account name for the Functions host's identity connection; set `AZURE_STORAGE_ACCOUNT_URL` to `https://STORAGE.blob.core.windows.net`, `COSMOS_ENDPOINT` from `az cosmosdb show`, and `DASHBOARD_ORIGIN` to the static website origin. The Function App's managed identity needs Storage Blob Data Owner, Storage Queue Data Contributor, and Cosmos DB Built-in Data Contributor. Set `API_BASE_URL` after the Container App has an HTTPS ingress URL. Do not set `COSMOS_KEY` in Azure; the code uses `DefaultAzureCredential` when that key is absent.
4. Create the Container App from GHCR with 0.25 vCPU, 0.5 GiB, min replicas 0, max replicas 2, external HTTPS ingress, and `/health` liveness/readiness probes. The deployment workflow updates an existing app; it does not create one.
5. Enable storage Event Grid system topic subscription for `Microsoft.Storage.BlobCreated`, subject prefix `/blobServices/default/containers/input/`, and the `dispatcher` function endpoint.
6. Upload the dashboard to `$web`; configure `web/config.js` with the Function App URL and set the Function CORS origin to the exact static site URL.
7. Confirm `/health`, `/version`, `/api/recent`, one valid JSON review, one invalid JSON or unsupported extension, retry exhaustion to `inference-requests-poison`, and a dashboard refresh.

## Runtime configuration

Function App settings needed after the resources exist:

- `AzureWebJobsStorage__accountName`: Storage account name; retain the default `AzureWebJobsStorage` identity-based host connection.
- `AZURE_STORAGE_ACCOUNT_URL`: `https://<storage>.blob.core.windows.net`; the queue client derives the queue endpoint.
- `COSMOS_ENDPOINT`: Cosmos account endpoint. Leave `COSMOS_KEY` unset; the Function managed identity uses `DefaultAzureCredential`.
- `API_BASE_URL`: Container App HTTPS URL, without a trailing slash.
- `EXPECTED_MODEL_VERSION`: `1.0.0`.
- `DASHBOARD_ORIGIN`: exact static website URL.
- `APPLICATIONINSIGHTS_CONNECTION_STRING`: project Application Insights connection string.

Before enabling Event Grid, deploy the Function package and confirm the `dispatcher` endpoint is registered. An Event Grid subscription targeting a missing endpoint fails validation.

## Important implementation note

Local development may use Azurite via the untracked `local.settings.json`. In Azure, the worker and dispatcher use managed identity for Blob, Queue, and Cosmos SDK operations, and the Functions host uses the default identity-based Storage connection. Apply the assignment's Blob, Queue, and Cosmos data-plane role assignments once as the subscription owner. Keep credentials out of GitHub and the repository. The CI deploy job intentionally does not create role assignments.
