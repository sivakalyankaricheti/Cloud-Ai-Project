# Cost report

## Initial estimate

The supplied capstone brief estimates approximately $0-$3 for 15 days with the required free grants, the API at zero replicas while idle, a small number of Storage transactions, and a capped workspace. The assignment sets a maximum project envelope of $25. This estimate is indicative and depends on region, subscription eligibility for free allowances, telemetry volume, alert configuration, and actual activity.

| Service | Planning assumption | Initial estimate |
|---|---|---:|
| Functions Flex Consumption | Low event volume within free grant | $0 |
| Container Apps | 0.25 vCPU / 0.5 GiB, 0-2 replicas, brief demos | $0 planned |
| Event Grid and Storage | A few files and queue operations | Under $0.20 |
| Cosmos DB | Free Tier, one 400 RU/s database | $0 planned |
| Log Analytics and Application Insights | Workspace daily cap 0.2 GB | $0 planned |
| Alert | One low-frequency alert | Under $0.50 |
| Total | No optional paid ACR; short demonstration | Approximately $0-$3 |

## Actual cost on day 15

**Pending:** add Cost Management screenshot/export filtered by `projet=dscc`, the actual total, dates, currency, and any untagged resource charges. Explain the difference from the initial estimate. Do not treat the planning estimate as actual spend.

## Cleanup proof

**Pending after defence:** attach terminal screenshots showing the project resource group no longer exists and `az group list -o table` contains no leftover `DefaultResourceGroup-*` group. Confirm the relevant project resources are deleted before signing this report.
