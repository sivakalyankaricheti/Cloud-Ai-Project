#!/usr/bin/env bash
# Foundation bootstrap for the integration subscription. Review and replace values first.
set -euo pipefail

: "${TEAM:?Set TEAM to a short team identifier}"
: "${LOCATION:?Set LOCATION to a policy-allowed region verified for Flex Consumption}"
: "${STORAGE:?Set STORAGE to a globally unique lowercase storage account name}"
: "${COSMOS:?Set COSMOS to a globally unique Cosmos DB account name}"
: "${LAW:?Set LAW to a unique workspace name}"
: "${APPINSIGHTS:?Set APPINSIGHTS to a unique Application Insights name}"
: "${FUNC:?Set FUNC to a globally unique Function App name}"
: "${ENV:?Set ENV to a Container Apps environment name}"
: "${API_APP:?Set API_APP to the Container App name}"
: "${GITHUB_OWNER:?Set GITHUB_OWNER to the lowercase GitHub owner}"
: "${GITHUB_REPO:?Set GITHUB_REPO to the lowercase repository name}"
: "${GITHUB_IDENTITY:?Set GITHUB_IDENTITY to a managed identity name}"

RG="rg-projet-${TEAM}"

az group create --name "$RG" --location "$LOCATION" --tags projet=dscc "equipe=$TEAM"

# Create Cosmos before other services to check regional student-subscription capacity.
# Select Free Tier only when the account is first created.
az cosmosdb create --name "$COSMOS" --resource-group "$RG" --locations "regionName=$LOCATION" \
  --enable-free-tier true
az cosmosdb sql database create --account-name "$COSMOS" --resource-group "$RG" \
  --name pipeline --throughput 400
az cosmosdb sql container create --account-name "$COSMOS" --resource-group "$RG" \
  --database-name pipeline --name inferences --partition-key-path /fileName

az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --allow-blob-public-access false
for container in input output rejected models; do
  az storage container create --account-name "$STORAGE" --name "$container" --auth-mode login
done
az storage queue create --account-name "$STORAGE" --name inference-requests --auth-mode login
az storage blob service-properties update --account-name "$STORAGE" --static-website \
  --index-document index.html --auth-mode login

# Keep monitoring resources in this group and cap daily ingestion.
az monitor log-analytics workspace create --resource-group "$RG" --workspace-name "$LAW" \
  --location "$LOCATION" --quota 0.2
LAW_ID=$(az monitor log-analytics workspace show --resource-group "$RG" --workspace-name "$LAW" --query id -o tsv)
az monitor app-insights component create --app "$APPINSIGHTS" --resource-group "$RG" \
  --location "$LOCATION" --workspace "$LAW_ID"

# Create the hosting environment. The Functions endpoint must be deployed before
# the Event Grid subscription is created, because Azure validates the endpoint.
LAW_CUSTOMER=$(az monitor log-analytics workspace show --resource-group "$RG" --workspace-name "$LAW" --query customerId -o tsv)
LAW_KEY=$(az monitor log-analytics workspace get-shared-keys --resource-group "$RG" --workspace-name "$LAW" --query primarySharedKey -o tsv)
az containerapp env create --name "$ENV" --resource-group "$RG" --location "$LOCATION" \
  --logs-workspace-id "$LAW_CUSTOMER" --logs-workspace-key "$LAW_KEY"
az functionapp create --name "$FUNC" --resource-group "$RG" --storage-account "$STORAGE" \
  --app-insights "$APPINSIGHTS" --flexconsumption-location "$LOCATION" \
  --runtime python --runtime-version 3.12 --instance-memory 512

# The owner applies data-plane permissions. The app identities do not receive
# subscription-wide permissions and the GitHub identity cannot create role assignments.
az functionapp identity assign --name "$FUNC" --resource-group "$RG"
FUNC_PID=$(az functionapp identity show --name "$FUNC" --resource-group "$RG" --query principalId -o tsv)
STORAGE_ID=$(az storage account show --name "$STORAGE" --resource-group "$RG" --query id -o tsv)
az role assignment create --role "Storage Blob Data Owner" --assignee-object-id "$FUNC_PID" \
  --assignee-principal-type ServicePrincipal --scope "$STORAGE_ID"
az role assignment create --role "Storage Queue Data Contributor" --assignee-object-id "$FUNC_PID" \
  --assignee-principal-type ServicePrincipal --scope "$STORAGE_ID"
az cosmosdb sql role assignment create --account-name "$COSMOS" --resource-group "$RG" --scope / \
  --principal-id "$FUNC_PID" --role-definition-id 00000000-0000-0000-0000-000000000002

# GitHub's identity trusts only the production environment in this repository.
az identity create --name "$GITHUB_IDENTITY" --resource-group "$RG" --location "$LOCATION"
GITHUB_PID=$(az identity show --name "$GITHUB_IDENTITY" --resource-group "$RG" --query principalId -o tsv)
GITHUB_CLIENT_ID=$(az identity show --name "$GITHUB_IDENTITY" --resource-group "$RG" --query clientId -o tsv)
TENANT_ID=$(az account show --query tenantId -o tsv)
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
az identity federated-credential create --name github-production --identity-name "$GITHUB_IDENTITY" \
  --resource-group "$RG" --issuer https://token.actions.githubusercontent.com \
  --subject "repo:${GITHUB_OWNER}/${GITHUB_REPO}:environment:production" \
  --audiences api://AzureADTokenExchange
RG_ID=$(az group show --name "$RG" --query id -o tsv)
az role assignment create --role Contributor --assignee-object-id "$GITHUB_PID" \
  --assignee-principal-type ServicePrincipal --scope "$RG_ID"

printf 'Configure GitHub Actions secrets AZURE_CLIENT_ID=%s, AZURE_TENANT_ID=%s, AZURE_SUBSCRIPTION_ID=%s\n' \
  "$GITHUB_CLIENT_ID" "$TENANT_ID" "$SUBSCRIPTION_ID"
printf 'Then deploy Functions, configure app settings, publish the API, and create the Event Grid subscription per infra/deploy.md\n'

echo "Foundation created. Continue with infra/deploy.md for identities, roles, app, event subscription, and evidence."
