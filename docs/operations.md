# Azure for Students operating constraints

| Constraint from brief | Project response |
|---|---|
| Regions restricted by subscription policy | Select one allowed region also listed for Flex Consumption; verify Container Apps and Cosmos capacity before provisioning. |
| No school tenant directory administration | Use the subscription owner's managed identity and federated credential setup; avoid app registration and directory queries. |
| ACR Tasks unavailable | CI builds the API image and publishes it to GHCR. |
| Static Web Apps may be blocked | Host the static dashboard in the storage account `$web` container. |
| Low service quotas | Use one Function App and one Container Apps environment, scale the API to zero, and keep maximum replicas at two. |
| Cosmos capacity/region unavailable | Try another allowed region, then use the assignment's Table Storage fallback and document it. |
| Contributor cannot assign roles | The subscription owner creates data-plane and identity assignments once; the CI identity stays Contributor on the resource group. |
| Shared $100 student credit | Set the project budget to $25 with 20%, 50%, and 80% alerts. Estimate spending below $5 and track actual cost on day 15. |
| Resources must be removed | After the defence, delete the project resource group and capture the empty-group proof plus a check for default resource groups. |

The estimate in the assignment is about $0-$3 for 15 days when free grants apply and the API remains idle between demonstrations. It is a planning estimate, not observed usage. The cost report must use Cost Management data filtered by the `projet=dscc` tag and explain differences. Avoid optional ACR Basic, active load tests, always-on replicas, and uncapped telemetry.
