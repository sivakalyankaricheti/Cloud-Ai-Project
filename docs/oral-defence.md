# Oral defence preparation

Each team member should explain their contribution and be ready to answer questions about another part. Adjust answers using results from the deployed team project.

1. **What is event-driven architecture?** Services react to events as they occur, so upload and prediction steps can run independently without a single always-on process.
2. **Why Event Grid?** It routes BlobCreated notifications to the dispatcher when a file arrives.
3. **Event Grid versus Storage Queue?** Event Grid announces that something happened; a queue holds work until a consumer can process it and supports retries.
4. **Why Azure Functions?** Functions run small event-triggered handlers without managing servers and can scale with incoming work.
5. **What is a poison queue?** It contains queue messages that failed their configured number of processing attempts, for inspection and recovery.
6. **What is idempotency?** Repeating the same operation has the same stored effect. Here, blob name plus ETag gives the same review version a stable result ID.
7. **Why Logistic Regression?** It is fast, compact, works well with sparse TF-IDF text features, and supplies a probability estimate.
8. **What is TF-IDF?** A text feature weighting scheme that gives more weight to words useful for distinguishing documents and less to common words.
9. **Why FastAPI?** It provides typed request validation, HTTP endpoints, and generated interactive API documentation.
10. **Why Docker?** It packages the API and its pinned dependencies into a consistent deployable image.
11. **What is Azure Container Apps?** A managed platform for deploying containerized services with HTTPS ingress and configurable scaling.
12. **Why minimum replicas zero?** It reduces idle compute use; the tradeoff is that the first request may wait for a cold start.
13. **What is Cosmos DB?** A managed NoSQL database that stores inference metadata and supports queries for recent results.
14. **What is Application Insights?** An Azure Monitor application telemetry service for requests, traces, dependencies, custom metrics, and alerts.
15. **What is CI/CD?** Continuous integration checks changes automatically; continuous deployment moves a verified build into the target environment.
16. **What is OIDC?** A federated identity flow that lets GitHub Actions obtain a short-lived Azure token without storing an Azure password.
17. **Why avoid secrets in GitHub?** A leaked static key or password can be reused; OIDC limits stored credentials and tokens are short-lived.
18. **How do you control cost?** Use the allowed region, zero minimum API replicas, a capped log workspace, budget alerts at 20/50/80 percent, actual cost checks, and resource deletion after defence.

**Model results:** the included fixed split has 2,400 training and 600 test reviews. Use the exact metrics in `../model/metrics.json`. The benchmark is small, balanced, and selected for clear sentiment, so it does not represent live customer prevalence.
