# Observability plan

The assignment calls for one workspace-based Application Insights instance, one explicitly provisioned Log Analytics workspace in the project group, a 0.2 GB/day workspace cap, two custom measures, one alert, and three useful KQL queries. Configure the OpenTelemetry distro in the API and Function App, and verify ingestion before the demonstration. Set the exact workspace resource ID to avoid creating an uncapped workspace outside the project group.

Custom measures: `inferences_total` increments once for each processed review, and `model_latency_ms` records inference duration. The worker emits an `InferenceCompleted` custom event with `fileName` and `duration` for slow-file analysis. Never log review text. Include file identifiers as dimensions only when cardinality remains bounded.

Example KQL (adjust table/column names to the selected Azure Monitor exporter and confirm results in the live workspace):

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

Create one metric alert for API failure rate above 5% over a 15-minute window or p95 latency above the agreed threshold. Attach a low-volume email action group. Trigger it deliberately with a controlled failing request, capture the alert firing evidence, and restore normal operation. The assignment's alert and KQL evidence must be collected in Azure; this repository does not fabricate screenshots or query output.
