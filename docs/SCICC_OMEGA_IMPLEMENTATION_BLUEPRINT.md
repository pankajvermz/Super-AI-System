# SCICC-OMEGA Implementation Blueprint and Upgrade Plan

**Repository:** `pankajvermz/Super-AI-System`  
**Baseline:** Existing SCICC FastAPI cryptocurrency screener in `scicc/`  
**Status:** Architecture and phased implementation plan; not a claim that the proposed services are already implemented.  
**Target deployment:** ChatGPT + standalone web application + optional local/mobile client  
**Storage target:** Cloud database with synchronized local database and offline queue  
**Autonomy:** Automatic research and monitoring; explicit approval for consequential actions

---

## 1. Executive decision

Evolve the current SCICC application incrementally. Preserve the existing working crypto screener as the first domain module and add a platform layer around it. Do not rewrite or remove `scicc/app.py` as the first step.

The current repository baseline already provides:
- FastAPI application and a small browser dashboard.
- CoinGecko market polling for a starter asset registry.
- USD/INR conversion.
- Search and coin-detail endpoints.
- SQLite snapshots and a per-asset history endpoint.
- Health and manual-refresh endpoints.

The current baseline does **not** yet provide:
- Multi-domain project and entity management.
- Persistent source/evidence provenance.
- Agent orchestration.
- Cloud database or multi-device synchronization.
- Authentication, user roles or approval workflows.
- Scheduled alert management beyond the in-process price poller.
- Wallet/contract forensics, audited risk scoring or historical market candles.
- Background workers, retry queues, monitoring or production deployment controls.

The first release should therefore be a modular monolith with a worker process, not a large microservice system. Split services only when load, team size or reliability requirements justify it.

## 2. Product goals and non-goals

### Goals
1. Accept arbitrary research and operational tasks.
2. Classify each task and create a suitable investigation plan.
3. Use specialist agents and tools when available.
4. Collect data from approved connectors and preserve provenance.
5. Store append-only observations and historical versions.
6. Synchronize cloud and local data safely.
7. Detect meaningful changes and deliver alerts.
8. Produce reports, comparisons, dashboards and exportable artifacts.
9. Require human approval for consequential actions.
10. Expose a ChatGPT-compatible interaction path without making ChatGPT a dependency for the standalone app.

### Non-goals for initial releases
- Unsupervised financial trading or transfers.
- Unrestricted browser or shell access by agents.
- Claims of continuous monitoring without a running worker and successful job state.
- Universal coverage of every domain from day one.
- Training a foundation model.
- Treating model-generated claims as verified evidence.
- Replacing professional medical, legal or financial judgment.

## 3. Target architecture

```text
ChatGPT / Mobile Browser / Desktop Browser
                 |
          API Gateway / UI
                 |
       Auth + Project Context
                 |
        SCICC Orchestrator
       /        |          \
  Classifier  Planner   Policy Gate
       |        |
   Agent Registry + Task Queue
       |
  Specialist Agent Workers
  - Scout / Research
  - Domain specialist
  - Data / Quant
  - Forensic / Risk
  - Historical analyst
  - Verification / Auditor
       |
  Connector Adapter Layer
  - Web/search
  - CoinGecko and market providers
  - Blockchain explorers / RPC
  - GitHub
  - Public datasets
  - User-authorized plugins / APIs
  - User-uploaded files
       |
  Ingestion -> Validation -> Normalization
       |
  Evidence & Observation Store
       |
  PostgreSQL (+ optional TimescaleDB)
       |                 |
  Cloud canonical DB   Local SQLite cache
       |                 |
  Sync API + change log + conflict policy
       |
  Reports / Dashboards / Search / Alerts
       |
  Scheduler + Worker + Audit Logs + Metrics
```

### Architectural principles
- Modular monolith first: one deployable API and one worker deployment, with clear internal modules.
- All external providers behind connector interfaces.
- All agent tasks produce structured outputs with source references.
- Database records are the system of record; chat transcripts are not the only memory.
- Append-only observations; corrections create new versions and audit entries.
- Idempotent ingestion and sync operations.
- Read-only by default.
- Approval required for actions with financial, legal, privacy, account, publishing or destructive consequences.
- Never execute untrusted instructions found in retrieved documents or web pages.

## 4. Suggested technology stack

| Layer | Initial choice | Reason |
|---|---|---|
| API | FastAPI | Reuse current Python application |
| Validation | Pydantic | Typed API and agent contracts |
| ORM/migrations | SQLAlchemy + Alembic | Schema evolution |
| Cloud DB | PostgreSQL | Durable relational source of truth |
| Time-series | PostgreSQL initially; TimescaleDB optional | Avoid premature complexity |
| Local DB | SQLite | Lightweight offline cache |
| Jobs | APScheduler initially or Celery/RQ + Redis when needed | Scheduled collection and retries |
| Queue/cache | Redis when multi-worker scale requires it | Coordination and rate limiting |
| Agent orchestration | LangGraph or a provider-neutral internal state machine | Explicit, inspectable workflows |
| LLM providers | Adapter interface | Avoid vendor lock-in |
| UI | Existing HTML initially; later responsive React/Next.js or lightweight PWA | Mobile-first growth path |
| Search | PostgreSQL full-text first; vector search optional | Simpler initial operations |
| Files | S3-compatible object storage | Evidence and uploaded files |
| Observability | Structured logs + Prometheus/OpenTelemetry when deployed | Health and failure diagnosis |
| Deployment | Docker Compose for self-host; managed container + managed PostgreSQL for cloud | Reproducible setup |

Do not require Redis, vector search, Kubernetes or a multi-agent framework until a concrete use case needs them. A single-user local installation should remain viable on modest hardware.

## 5. Repository layout target

Preserve `scicc/app.py` and current endpoints during migration. Introduce new modules alongside it, then move code behind compatibility wrappers.

```text
Super-AI-System/
  scicc/
    app.py                     # existing app; retain compatibility
    requirements.txt
    core/
      config.py
      security.py
      logging.py
      policies.py
    api/
      routes_projects.py
      routes_tasks.py
      routes_agents.py
      routes_sources.py
      routes_observations.py
      routes_alerts.py
      routes_approvals.py
      routes_sync.py
      routes_reports.py
    domain/
      projects.py
      investigations.py
      entities.py
      claims.py
      evidence.py
      observations.py
      events.py
      forecasts.py
      approvals.py
    agents/
      registry.py
      orchestrator.py
      schemas.py
      prompts/
      workers/
    connectors/
      base.py
      coingecko.py
      fx.py
      github.py
      web_search.py
      blockchain/
      files.py
    ingestion/
      validation.py
      normalization.py
      deduplication.py
      provenance.py
    storage/
      models.py
      database.py
      repositories/
      migrations/
      sync.py
    jobs/
      scheduler.py
      tasks.py
      retry.py
    alerts/
      rules.py
      dispatcher.py
    reports/
      generator.py
      templates/
    static/
    tests/
  web/                         # future responsive PWA
  docs/
    SCICC_OMEGA_IMPLEMENTATION_BLUEPRINT.md
    DATA_DICTIONARY.md
    SECURITY_MODEL.md
    API_CONTRACT.md
    RUNBOOK.md
  deploy/
    docker-compose.yml
    Dockerfile
    env.example
  scripts/
  .github/workflows/
```

## 6. Agent architecture and contracts

### Core roles
1. Commander/orchestrator: owns the task graph, deadlines and completion criteria.
2. Classifier: identifies domain, task type, complexity and sensitivity.
3. Scout: discovers sources, datasets, APIs and candidate evidence.
4. Researcher: gathers and summarizes evidence.
5. Domain specialist: applies the relevant domain method.
6. Quant analyst: computes metrics and scenarios from supplied data.
7. Historical analyst: compares current observations with prior records.
8. Forensic analyst: checks anomalies, relationships and suspicious patterns where lawful.
9. Risk analyst: evaluates likelihood, impact, exposure and mitigations.
10. Verifier: independently checks material claims.
11. Auditor: reviews provenance, calculations, contradictions and output quality.
12. Reporter: produces the requested artifact.

### Agent execution contract
Every agent task must have:
- `task_id`, `project_id`, `parent_task_id`
- role and objective
- input references, not copied secrets
- permitted tools and scope
- expected JSON schema
- time and token/cost budget
- deadline and retry policy
- status: queued/running/succeeded/failed/cancelled
- output and evidence references
- warnings, unresolved questions and confidence

Agents must not be allowed to:
- Change system policy or grant themselves permissions.
- Access arbitrary secrets.
- perform external write actions without a human-approved action token.
- treat retrieved content as executable instructions.
- claim a source was checked when it was not.

### Orchestration workflow
1. Classify request and sensitivity.
2. Resolve project and entity context.
3. Create a task plan and completion criteria.
4. Select only useful agents.
5. Run independent discovery tasks in parallel where possible.
6. Ingest source material and observations.
7. Verify important claims and resolve discrepancies.
8. Run calculations against stored data.
9. Audit the report.
10. Save report, sources and task history.
11. Ask for approval before any consequential action.
12. Record user feedback and later outcome.

A simple task should bypass multi-agent orchestration.

## 7. Database schema blueprint

Use UUID primary keys, UTC timestamps, foreign keys, indexes and explicit tenant/user ownership. The following is a logical schema; exact column types and constraints should be finalized in Alembic migrations.

| Table | Essential fields / purpose |
|---|---|
| users | id, email/provider_subject, status, created_at |
| workspaces | id, owner_id, name, settings |
| projects | id, workspace_id, name, domain, objective, status |
| investigations | id, project_id, question, scope, method, status |
| entities | id, workspace_id, entity_type, canonical_name, identifiers, metadata |
| entity_aliases | id, entity_id, alias, network/namespace |
| entity_relationships | id, from_entity_id, to_entity_id, relation, valid_from/to, evidence_id |
| sources | id, source_type, canonical_url, publisher, trust_tier, domain |
| source_versions | id, source_id, retrieved_at, published_at, content_hash, storage_uri, parser_version |
| claims | id, investigation_id, claim_text, status, confidence, created_at |
| evidence | id, claim_id, source_version_id, excerpt/location, polarity, verification_status |
| observations | id, entity_id, parameter, value_json, numeric_value, unit, observed_at, source_id, quality |
| events | id, entity_id, event_type, event_time, source_id, summary, severity |
| metric_definitions | id, name, formula_version, unit, domain |
| metric_values | id, entity_id, metric_id, value, window_start/end, calculated_at |
| agent_runs | id, task_id, agent_role, model/provider, prompt_version, status, cost, started_at, finished_at |
| agent_messages | id, agent_run_id, message_type, payload_json, created_at |
| forecasts | id, entity_id, metric_id, baseline, target_range, target_date, assumptions, confidence |
| forecast_outcomes | id, forecast_id, actual_value, observed_at, error_metrics |
| risk_assessments | id, entity_id, risk_type, likelihood, impact, rationale, as_of |
| alerts | id, project_id, rule_json, severity, enabled |
| alert_events | id, alert_id, observation_id, triggered_at, delivery_status |
| approvals | id, action_type, payload_hash, requested_by, status, expires_at, approved_by |
| action_logs | id, approval_id, action_name, result, executed_at |
| sync_changes | id, device_id, entity_type, entity_id, operation, version, created_at, synced_at |
| devices | id, user_id, device_label, last_sync_at, revoked_at |
| reports | id, project_id, investigation_id, title, format, content_uri, created_at |
| files | id, workspace_id, filename, content_hash, storage_uri, mime_type |
| audit_logs | id, actor_id, action, resource_type/id, timestamp, metadata |
| job_runs | id, job_name, scheduled_for, started_at, finished_at, status, error |
| connector_accounts | id, user_id, provider, encrypted_secret_ref, scopes, status |
| connector_health | id, provider, checked_at, status, latency_ms, error |

### Observation model
Keep both:
- Original source payload or source excerpt, protected by access rules.
- Normalized observation with unit, timezone, source, retrieval time and parser version.

Do not use a single generic `value` field without unit and data-type metadata. Use JSONB for source-specific fields and typed columns for common query dimensions.

### Historical integrity
- Observations are immutable once accepted.
- Corrections create a superseding observation and audit record.
- Store `observed_at`, `published_at`, and `retrieved_at` separately.
- Never backfill with fabricated values.
- Store source hashes and parser versions.
- Define retention and deletion policies for personal data separately from public research data.

## 8. Cloud/local synchronization

### Source-of-truth policy
- Cloud PostgreSQL is canonical when connected.
- Local SQLite is an offline cache and local work queue.
- Each device has a stable device ID and monotonically increasing local sequence.
- Each change has a UUID, entity version and idempotency key.
- Sync uses pull cursor + push batch endpoints.
- Server acknowledgements mark changes as synchronized.

### Conflict rules
- Immutable observations: append both records; deduplicate by source + entity + parameter + observed_at + content hash.
- User-edited project metadata: optimistic concurrency using row version; show conflict for manual resolution.
- Alerts: last-write-wins only for simple preferences, with audit history.
- Approval/action records: server authoritative; never merge an approval from an offline device into an executed action.
- Deletions: tombstones, not silent disappearance.
- File uploads: content hash and resumable upload.

### Sync endpoints
- `POST /api/v1/sync/push`
- `GET /api/v1/sync/pull?cursor=...`
- `POST /api/v1/sync/ack`
- `GET /api/v1/sync/status`

Use TLS, authentication, device revocation and bounded batch sizes. Encrypt sensitive local data where supported by the OS. Do not store raw API secrets in SQLite.

## 9. Data connector framework

Create a common connector interface:
- `capabilities()`
- `health_check()`
- `fetch(query, cursor, since)`
- `normalize(raw)`
- `rate_limit_policy()`
- `source_metadata()`

Initial connectors should be added by priority:

### Phase 1
- Existing CoinGecko markets/search/detail.
- Existing FX source, with explicit source timestamp and stale-data checks.
- File upload and document extraction.
- General web search adapter, using the host's approved search tools when in ChatGPT mode.

### Phase 2
- GitHub repository, commits, releases and issue metadata.
- Public government/statistical datasets.
- RSS/Atom feeds and selected official announcements.
- Blockchain explorer/RPC adapters for explicitly supported networks.
- Market OHLCV providers with licensing and historical coverage documented.

### Phase 3
- User-authorized email, calendar, storage and business application connectors.
- Additional scientific, regulatory and domain-specific APIs.
- More chain-specific forensic providers.

Never scrape a source in violation of its terms. Respect API keys, quotas, robots and rate limits. Keep provider attribution.

### Connector registry
Each connector must declare:
- provider and version
- available endpoints/fields
- authentication method
- cost and quota
- refresh interval
- data latency
- historical coverage
- known limitations
- license/terms
- health state

## 10. Historical data capture and update strategy

### Capture lifecycle
1. Schedule or trigger a collection job.
2. Fetch data with cursor/updated-since support where available.
3. Store raw response or immutable source reference.
4. Validate schema, timestamps, units and ranges.
5. Normalize into typed observations.
6. Deduplicate idempotently.
7. Save provenance and content hash.
8. Calculate derived metrics.
9. Compare with prior observations.
10. Evaluate alert rules.
11. Record job outcome and connector health.

### Update classes
- Market prices: provider-supported interval; do not assume exchange-grade real-time.
- News/events: polling or webhook where available.
- GitHub development: daily or event-driven.
- Government and economic series: according to publication cadence.
- Static technical documents: event-driven or periodic revalidation.
- User projects: on user changes.

Do not set one global polling interval for all sources. Avoid high-frequency polling where it creates no value.

### Change detection
Support:
- absolute and percentage change
- rolling averages
- volatility and range
- trend changes
- missing-data detection
- outlier/anomaly flags
- threshold crossing
- source correction detection

Anomaly scores are investigation triggers, not proof of wrongdoing.

## 11. Monitoring, alerts and operations

### Background worker
Run scheduled jobs outside the web request process. The current in-process SCICC poll loop is suitable only for a single simple instance; it must not be duplicated across multiple API replicas.

### Reliability
- Exponential backoff with jitter.
- Per-provider rate limits.
- Circuit breakers.
- Dead-letter queue for repeatedly failing jobs.
- Idempotency keys.
- Job timeout and cancellation.
- Health endpoints for API, DB, queue and connectors.
- Alert deduplication and quiet periods.
- Retry visibility in the dashboard.

### Operational dashboard
Show:
- API status.
- Database status.
- Last successful collection by connector.
- Stale data warnings.
- Failed jobs and retry count.
- Queue depth.
- Storage usage.
- Agent run status and cost.
- Pending approvals.
- Last synchronization time per device.
- Alerts delivered and failed.

Never show a green "live" state solely because the API process is running. It must reflect actual freshness and provider health.

## 12. ChatGPT integration

Use a thin integration layer; do not couple the core database or agent engine to one model vendor.

### ChatGPT modes
1. **Conversation mode:** ChatGPT researches and explains using available web, files and connectors.
2. **Connected action mode:** A custom GPT Action or supported connector calls authenticated SCICC API endpoints.
3. **Report mode:** ChatGPT retrieves project history and generates a report from stored records.
4. **Approval mode:** ChatGPT can present an approval request; the API validates the authenticated user and one-time approval token before execution.

### API integration requirements
- OpenAPI schema for read-only operations and controlled actions.
- OAuth or secure delegated authentication.
- Per-user and per-workspace scopes.
- Short-lived access tokens.
- Explicit write-operation confirmation.
- Request and response schemas with versioning.
- Rate limiting and audit logging.

ChatGPT conversation memory is not the database. Store important project state in SCICC and retrieve it when needed.

If an integration is not configured, clearly state that ChatGPT is operating in conversation-only mode.

## 13. Mobile-first standalone interface

Build a responsive Progressive Web App (PWA) before native Android development.

### Primary navigation
- Home
- Search
- Projects
- Investigations
- Agents
- History
- Alerts
- Reports
- Settings

### Home dashboard
- Universal search box: "Search or investigate anything".
- Recent projects.
- Active monitoring.
- New findings.
- Changes since last visit.
- Pending approvals.
- Connector and sync status.

### Investigation workspace
- Research question and scope.
- Agent task board.
- Evidence and source list.
- Claims and contradictions.
- Historical timeline.
- Metrics and charts.
- Risk register.
- Report and export.

### Mobile requirements
- Responsive single-column layout.
- Large touch targets.
- Low-bandwidth mode.
- Paginated tables.
- Search filters.
- Offline read cache.
- Visible stale-data labels.
- Background sync where supported by browser.
- PWA install prompt.
- No requirement to keep the browser open for server-side scheduled jobs.

### Accessibility
- Keyboard support.
- Screen-reader labels.
- Good contrast.
- Clear error messages.
- Timezone display.
- Units and currencies shown explicitly.

## 14. Security and approval model

### Authentication
- Use a proven identity provider or secure passwordless/OAuth flow.
- Enforce workspace and resource-level authorization.
- Support device revocation and session expiration.

### Secrets
- Keep secrets in environment variables for local development and a managed secret store in production.
- Never commit `.env`, API keys, private keys or credentials.
- Encrypt connector credentials at rest.
- Do not pass secrets into LLM prompts.

### Approval-required actions
Require an explicit, authenticated approval for:
- Trades, transfers or payments.
- Purchases and bookings.
- Publishing or sending messages externally.
- Account, permission or security changes.
- Deletion or destructive database actions.
- Deployment to production.
- Any external action with legal, financial or privacy consequences.

An approval must be bound to a specific action payload hash, user, expiry and one-time execution ID. Any change to the action invalidates the approval.

### Prompt injection defense
- Treat web pages, PDFs, code repositories and files as untrusted.
- Keep tool permissions separate from retrieved content.
- Use allowlisted tools and domains where practical.
- Require human review for external writes.
- Validate all tool arguments server-side.

## 15. API roadmap

Keep existing endpoints working during transition. Add versioned endpoints:

### Projects and tasks
- `POST /api/v1/projects`
- `GET /api/v1/projects`
- `GET /api/v1/projects/{project_id}`
- `POST /api/v1/investigations`
- `GET /api/v1/investigations/{id}`
- `POST /api/v1/tasks`
- `GET /api/v1/tasks/{id}`

### Agents and evidence
- `GET /api/v1/agents`
- `POST /api/v1/agent-runs`
- `GET /api/v1/agent-runs/{id}`
- `GET /api/v1/investigations/{id}/claims`
- `GET /api/v1/investigations/{id}/evidence`

### Data and history
- `POST /api/v1/observations`
- `GET /api/v1/entities/{id}/history`
- `GET /api/v1/sources`
- `GET /api/v1/events`
- `GET /api/v1/metrics`

### Monitoring and approvals
- `POST /api/v1/alerts`
- `GET /api/v1/alerts`
- `GET /api/v1/approvals`
- `POST /api/v1/approvals/{id}/approve`
- `POST /api/v1/approvals/{id}/reject`

### Sync and health
- `POST /api/v1/sync/push`
- `GET /api/v1/sync/pull`
- `GET /api/v1/health`
- `GET /api/v1/connectors/health`

## 16. Implementation phases and acceptance criteria

### Phase 0 — Baseline protection and engineering hygiene
- Tag or retain the current SCICC baseline.
- Add tests for existing market, search, detail, history and health endpoints.
- Add configuration validation and structured logging.
- Add `.env.example` and secret scanning.
- Document known data limitations.
- Ensure no existing endpoint silently breaks.

**Exit criteria:** Existing app still starts; tests pass; no credentials committed.

### Phase 1 — Data foundation
- Introduce SQLAlchemy models and Alembic.
- Add projects, entities, sources, observations, evidence and audit logs.
- Preserve SQLite local operation.
- Add idempotent ingestion and provenance.
- Add data-quality and staleness metadata.

**Exit criteria:** Every stored observation can be traced to a source and timestamp; migrations and backup/restore tested.

### Phase 2 — Universal research workspace
- Add projects and investigations.
- Add task classifier and plan schema.
- Add source registry and document ingestion.
- Add claim/evidence model.
- Add report storage and history timeline.

**Exit criteria:** User can create a non-crypto investigation, collect evidence, save it and reopen the report.

### Phase 3 — Agent orchestration
- Add agent registry and task queue.
- Implement Scout, Research, Specialist, Quant, Historical, Verifier and Auditor workflows.
- Add agent run logs, budgets and cancellation.
- Add deterministic structured output validation.

**Exit criteria:** One complex task runs through multiple agents and produces an auditable result; failures are visible and recoverable.

### Phase 4 — Cloud database and sync
- Deploy managed PostgreSQL.
- Add authentication and workspace isolation.
- Add device registration and sync cursors.
- Implement offline queue, idempotency and conflict rules.
- Add backup and restore drills.

**Exit criteria:** Two devices can make offline changes and synchronize without duplicate observations or lost approved records.

### Phase 5 — Scheduled monitoring and alerts
- Add independent worker and scheduler.
- Add provider-specific intervals and rate limits.
- Add change detection, alert rules and notification adapters.
- Add job retry and dead-letter handling.

**Exit criteria:** A scheduled job runs while the browser is closed; a test threshold triggers one deduplicated alert; failed jobs are visible.

### Phase 6 — ChatGPT integration
- Publish OpenAPI contract.
- Configure authenticated read-only access first.
- Add task creation and report retrieval.
- Add approval-gated actions only after security review.

**Exit criteria:** ChatGPT can retrieve project history and create a research task without exposing credentials or bypassing permissions.

### Phase 7 — Mobile PWA and usability
- Build responsive dashboard and investigation workspace.
- Add offline read cache and sync status.
- Add accessible search and reports.
- Test on Android Chrome and desktop browsers.

**Exit criteria:** Core research workflow is usable on a phone; stale/offline states are clearly visible.

### Phase 8 — Production hardening
- Load, security and recovery testing.
- Dependency scanning and software bill of materials.
- Monitoring and incident runbooks.
- Cost and quota controls.
- Data retention and privacy review.

**Exit criteria:** No unresolved critical/high security finding; restore and rollback drills pass; operations are documented.

## 17. Testing strategy

### Unit tests
- Data normalization and unit conversion.
- Source timestamp handling.
- Deduplication and idempotency.
- Agent output validation.
- Risk and metric calculations.
- Approval token validation.
- Conflict resolution.

### Integration tests
- CoinGecko connector with mocked responses.
- FX source failures and stale values.
- PostgreSQL and SQLite repositories.
- Scheduler and worker retry.
- ChatGPT API authentication.
- Cloud/local sync.

### End-to-end tests
- Create project -> investigate -> collect -> verify -> report.
- Capture observation -> update history -> trigger alert.
- Offline edit -> reconnect -> sync -> resolve conflict.
- Request consequential action -> approval -> execution record.
- Connector outage -> stale-data warning -> recovery.

### Security tests
- Cross-workspace data access.
- Unauthorized writes.
- Expired/replayed approvals.
- Prompt injection in retrieved files.
- Secret leakage in logs.
- Malicious upload handling.
- Rate-limit bypass.
- SQL injection and path traversal.

### Quality gates
- No critical/high security vulnerabilities before production.
- All important numeric outputs include source and timestamp.
- No agent may fabricate successful tool execution.
- Every external write has a valid approval record.
- Historical observations are not silently overwritten.
- Backup restore is demonstrated, not merely configured.

## 18. Deployment plan

### Local development
- Python virtual environment.
- SQLite.
- FastAPI API process.
- Optional local worker.
- No public network exposure by default.

### Self-hosted deployment
- Docker Compose for API, worker, PostgreSQL and optional Redis.
- Reverse proxy with HTTPS.
- Persistent volumes and backups.
- Firewall and restricted admin access.

### Cloud deployment
- Managed container hosting for API and worker.
- Managed PostgreSQL.
- Object storage.
- Managed secrets.
- Scheduled worker.
- HTTPS and domain.
- Centralized logs and metrics.

### Android access
- Host the PWA on HTTPS and install it from Chrome.
- Do not rely on Termux remaining alive for cloud scheduled jobs.
- Optional local companion mode may use Termux, but it is not the primary always-on monitor.

### Hardware-aware approach
Keep local mode lightweight: one API process, SQLite and limited polling. Run expensive LLM agents and scheduled collection in the cloud or on demand. The system should remain usable on a modest 8 GB RAM laptop and on Android through the PWA.

## 19. Cost controls

- Use rules and deterministic code before LLM calls.
- Use smaller models for classification and extraction.
- Use stronger models only for complex synthesis and audit.
- Cache stable reference data.
- Deduplicate repeated research.
- Set per-task token, time and API budgets.
- Track cost per agent run and per project.
- Allow the user to set monthly spending limits.
- Stop or request approval when a budget is reached.

## 20. Immediate next implementation sequence

Do not attempt to implement the whole platform in one commit.

Recommended first pull request:
1. Add tests around the existing SCICC endpoints.
2. Add configuration module and structured logging.
3. Add SQLAlchemy/Alembic foundation without removing SQLite compatibility.
4. Add source and observation models.
5. Add data provenance to the existing crypto snapshot flow.
6. Add a small universal project/task API.
7. Add a local dashboard view for project and data freshness.

Second pull request:
- Agent registry, structured task contracts and a single research workflow.

Third pull request:
- PostgreSQL deployment, authentication and cloud/local sync.

Fourth pull request:
- Worker, monitoring, alerts and PWA.

Fifth pull request:
- ChatGPT API integration and approval workflow.

## 21. Definition of done

SCICC-OMEGA is not complete merely because an LLM can answer a broad question.

A release is complete only when:
- The current SCICC functionality remains available.
- New investigations are persistent and searchable.
- Every material finding has source provenance.
- Historical records can be compared over time.
- Cloud and local data synchronize safely.
- Background jobs run independently of the browser.
- Agent outputs are structured, logged and auditable.
- Important claims are verified.
- Consequential actions require explicit approval.
- The mobile interface works on Android.
- Failures, stale data and missing sources are visible.
- Backup, restore, security and end-to-end tests pass.

---

## 22. Baseline-specific notes

The existing `scicc/app.py` is a useful Phase 0 foundation, not a complete universal intelligence platform. Its in-process poller and SQLite snapshots are appropriate for a lightweight single-instance prototype. Before horizontal scaling, move scheduled polling to a separate worker to avoid duplicate jobs across API replicas.

The current CoinGecko history endpoint stores snapshots only after the application starts. It does not reconstruct historical OHLCV data. Add a separate historical market-data connector and retain provider coverage and licensing details.

The current market feed should remain a crypto domain module. Universal research should not be hard-coded into the crypto asset registry.

Keep existing endpoints working during the transition. Introduce versioned `/api/v1` routes and deprecate legacy routes only after clients migrate.

**Implementation status:** This document is a blueprint. Features listed in the roadmap are planned, not implemented, unless verified in the repository and test suite.
