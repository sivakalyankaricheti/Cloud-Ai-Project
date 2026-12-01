# Azure and GitHub deployment guide

This runbook uses the repository's existing infrastructure script and GitHub Actions workflows. It is an execution guide; cloud resources and GitHub deployments remain pending until the team connects the correct accounts and supplies the selected region and repository. Do not paste passwords, access tokens, storage keys, or Cosmos keys into chat or commit them to Git.

## Access and choices needed first

Before a cloud deployment, collect these values with the team:

- GitHub owner and repository name, and a GitHub account with permission to push code and configure Actions.
- Azure tenant and subscription for the assignment, with Azure CLI signed in as the subscription owner or a delegated administrator.
- A region permitted by student-subscription policy and supported by Cosmos DB, Container Apps, and Functions Flex Consumption.
- Approval for the project resources under the assignment's $25 ceiling. The $0–$3 figure is an estimate, not a quote or measured bill.
- Globally unique lowercase names for the Storage account, Cosmos account, Function App, and other resources. Use the `TEAM` identifier consistently.

The subscription owner must be able to create the resource group, services, managed identities, and scoped role assignments. The GitHub identity receives Contributor only at the project resource group; it must not receive subscription-wide permissions or role-assignment rights.

## 1. Prepare and publish the GitHub repository

1. Sign into GitHub and create or select the project repository. Keep it private unless the professor requires public access. Ensure the repository includes `.github/workflows/ci.yml`, `.github/workflows/deploy.yml`, `infra/`, `api/`, `functions/`, `model/`, `web/`, and `docs/`.
2. From the project folder, inspect the current branch and remote before pushing:

   ```bash
   git status --short --branch
   git remote -v
   ```

3. If this folder is not yet attached to the intended repository, add the GitHub remote and push the project branch (replace the placeholders):

   ```bash
   git remote add origin https://github.com/OWNER/REPOSITORY.git
   git add .
   git commit -m "Prepare sentiment pipeline project"
   git branch -M main
   git push -u origin main
   ```

   If `origin` already exists, verify it points to the right team repository and do not add a second remote. Review `git status` and the staged file list before committing. Do not commit `.env`, `local.settings.json`, passwords, tokens, connection strings, Azure publish profiles, or account keys.

4. Open **Actions** in GitHub and confirm the `ci` workflow runs on the `main` push. It installs pinned dependencies, retrains the model, runs lint and API checks, and builds the container image. Capture the green run. The workflow publishes `ghcr.io/OWNER/REPOSITORY/api` after a successful push to `main`.
5. In the repository's **Packages**, decide whether the GHCR package will be public or private. A private package needs a read-only pull credential configured as a Container App secret; never place that token in the workflow source or project documentation.

## 2. Verify Azure subscription and region

Open Azure Cloud Shell or a local terminal with Azure CLI installed. Sign in, select the assignment subscription explicitly, and record its ID privately for GitHub Actions:

```bash
az login
az account list --output table
az account set --subscription "SUBSCRIPTION_ID"
az account show --query "{name:name,id:id,tenantId:tenantId,state:state}" --output table
az account list-locations --query "[].name" --output table
```

Confirm the policy-allowed region with the subscription owner and check the regional availability/quotas for Cosmos DB, Container Apps, Application Insights, and Functions Flex Consumption before creating anything. The project resource plan needs one common region where possible. Record the chosen region and any blocked services in `docs/time-log.md` after the team confirms them. Do not start the bootstrap with an unverified region.

## 3. Create the Azure foundation

1. Review `infra/bootstrap.sh` and `infra/deploy.md`. The bootstrap creates a project resource group, Cosmos account/database/container, Storage account/containers/queue, Log Analytics, Application Insights, Container Apps environment, Function App, Function managed identity, GitHub user-assigned managed identity, and scoped role assignments.
2. Run the bootstrap from Azure Cloud Shell or another Bash environment after all names and the region have been approved. Set every required variable in that shell session; do not save credentials in a file:

   ```bash
   export TEAM="team-short-name"
   export LOCATION="approved-region"
   export STORAGE="teamreviews12345"
   export COSMOS="globallyunique-cosmos-name"
   export LAW="unique-log-workspace"
   export APPINSIGHTS="unique-app-insights-name"
   export FUNC="globally-unique-function-name"
   export ENV="container-apps-environment"
   export API_APP="sentiment-api"
   export GITHUB_OWNER="github-owner"
   export GITHUB_REPO="repository-name"
   export GITHUB_IDENTITY="sentiment-github-identity"
   bash infra/bootstrap.sh
   ```

   Replace the example Storage name if it is already taken; Storage names must be globally unique, lowercase, and 3–24 characters. The script creates resources and can incur charges. It should be run only in the approved subscription after the team agrees to the project budget and cleanup date.

3. Verify the resource group and the first created services in Azure Portal or CLI. Cosmos DB is created first so a regional quota/capacity problem is discovered early. If Cosmos creation fails, stop and ask the subscription owner to select another policy-approved region or obtain the professor's approval for the documented Table Storage fallback. Do not leave a partial paid resource group running unnoticed.
4. Keep the bootstrap output containing the GitHub identity's client ID, tenant ID, and subscription ID private until the values are entered into the GitHub Actions secret fields. These identifiers are not passwords, but should still be treated as account configuration.

## 4. Configure GitHub OIDC deployment

1. In GitHub, open **Settings → Environments**, create the environment named exactly `production`, and optionally add a required reviewer if the repository and class workflow allow it.
2. Under **Settings → Secrets and variables → Actions → Secrets**, add:

   - `AZURE_CLIENT_ID` — client ID printed by bootstrap.
   - `AZURE_TENANT_ID` — tenant ID printed by bootstrap.
   - `AZURE_SUBSCRIPTION_ID` — selected subscription ID printed by bootstrap.

   Do not add a client secret. The workflow signs in through GitHub OIDC and the federated credential created for `repo:OWNER/REPOSITORY:environment:production`.

3. Under **Actions → Variables**, add:

   - `AZURE_RESOURCE_GROUP` — `rg-projet-TEAM` from bootstrap.
   - `CONTAINER_APP_NAME` — the planned Container App name.
   - `FUNCTION_APP_NAME` — the Function App name.
   - `API_BASE_URL` — the Container App HTTPS URL after the API app has been created.

4. Confirm the federated credential subject exactly matches the actual owner, repository, and `production` environment. A mismatch causes Azure login to fail. The identity's Contributor assignment must be scoped only to the project resource group.
5. Push a small approved change and verify **Actions → ci** is green. After foundation setup and first deployment, run **Actions → deploy → Run workflow** and verify the OIDC login, Container App image update, Functions package deployment, and `/version` check all succeed. Capture the full green CI and deploy run without exposing secret values.

## 5. Deploy and configure the application

The current deployment workflow updates existing resources; it does not create the Container App or configure every service. Complete the remaining order from `infra/deploy.md`:

1. Build/publish the image with CI. Configure GHCR as public or configure the Container App to pull the private package with a least-privilege read-only token stored only in an Azure Container App secret.
2. Create the Container App in the existing environment with external HTTPS ingress, 0.25 vCPU, 0.5 GiB, minimum replicas 0, maximum replicas 2, and `/health` probes. Note its HTTPS URL and set the `API_BASE_URL` GitHub Actions variable.
3. Configure the API's `CORS_ORIGINS` to the exact Blob static website origin (the `$web` website endpoint); do not use `*` for the deployed site. Retrieve the origin and apply it to the Container App:

   ```bash
   SITE_ORIGIN=$(az storage account show --name STORAGE_ACCOUNT --resource-group RESOURCE_GROUP --query primaryEndpoints.web -o tsv | sed 's#/$##')
   az containerapp update --name API_APP --resource-group RESOURCE_GROUP --set-env-vars "CORS_ORIGINS=$SITE_ORIGIN"
   az functionapp cors add --name FUNCTION_APP --resource-group RESOURCE_GROUP --allowed-origins "$SITE_ORIGIN"
   ```

   Configure the Function App settings and identity roles as listed in `infra/deploy.md`: Storage account URL, Cosmos endpoint, API URL, dashboard origin, Application Insights connection string, Blob/Queue/Cosmos data roles. Leave `COSMOS_KEY` unset so the managed identity is used.
4. Deploy the Functions package. Verify the dispatcher Function endpoint is present before creating an Event Grid subscription. Add the BlobCreated subject filter for the `input` container.
5. Set `web/config.js` `apiBaseUrl` to the Container App HTTPS URL and publish `web/` to the Storage `$web` container. For example, from a signed-in Azure CLI after replacing the variable:

   ```bash
   az storage blob upload-batch --account-name STORAGE_ACCOUNT --destination '$web' --source web --auth-mode login --overwrite
   ```

   Set `CORS_ORIGINS` on the Container App to the exact website origin. Set Function CORS to that same origin for `/api/recent`. Avoid committing environment-specific URLs if the repository is shared across environments; update the deployment copy or configure the public endpoint during release.

6. Test the deployed website and complete workflow: open the static site; confirm the model API health; submit a positive and negative review; upload one valid JSON and one malformed/unsupported file; verify queueing, output Blob, Cosmos record, dashboard result, retry and poison behavior; wait for Container Apps to scale to zero; then confirm it wakes on the next prediction.

## 6. Capture evidence and manage spend

Capture genuine screenshots for the evidence list in `docs/evidence-checklist.md`: green CI and OIDC deployment, resource group and region, storage containers/queue/Event Grid, Container App/scale-to-zero, Functions, Cosmos record, live dashboard prediction, Application Insights, fired alert, and all three KQL results. Redact personal review text, resource IDs where required, and all credentials.

Use the Azure Cost Management view for the actual date range and project resource group/tag. Compare actual charges against the $25 ceiling and discuss the result; do not report the $0–$3 planning estimate as actual. After the defence and evidence capture, delete the project resource group and verify the group and its resources are absent. Save the deletion verification. Update the report and presentation with the actual cost and cleanup evidence only when these steps have happened.

## Current local website

The `web/` dashboard is currently a local demo page. Its screenshot shows the benchmark metrics, clearly labelled sample rows, local API health, and a successful live local prediction. The sample table is explicitly marked as sample data; Azure recent predictions appear only after the deployed Function feed is configured. Local preview defaults in `web/config.js` must be changed to the Container App endpoint before static publication.
