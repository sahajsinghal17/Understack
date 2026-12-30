# Understack

> Go beneath the code.

Understack is a developer-education platform for students and aspiring software engineers who want to learn how to navigate, understand, and investigate real software repositories. It combines interactive repository exploration, semantic code retrieval, feature tracing, and objectively assessed learning missions.

**Project status (30 December 2026):** Product discovery, MVP scope, technology selection, system design (S1–S9), and the detailed 11-milestone implementation roadmap are approved. M1.1 and M1.2 are complete; the frontend scaffold is committed and pushed. M1.3 is complete: backend dependencies are locked, the live API is verified, and all 16 foundation tests pass. M1.4 is complete: PostgreSQL 17.12 with pgvector 1.0.0 and Redis 8.12.2 started successfully, both containers reported healthy, and SQL/vector/Redis smoke checks passed. M1.5 integration code and dependencies are in place; 26 automated tests pass, offline migration generation passes, and Sahaj reports the worker workflow works. Live migration/readiness evidence is still to be recorded; design discussion is next, before implementing M1.6. Model training and deployment have not started.

## Product vision

Understack should help learners develop the practical skills needed to work in unfamiliar codebases, including:

- Understanding a repository's architecture and locating relevant source code.
- Tracing functionality across files, modules, and symbols.
- Investigating reported symptoms and narrowing down potential fault locations.
- Reasoning about source evidence instead of relying on unchecked AI-generated explanations.

The signature workflow combines semantic feature search, structural exploration, and active learning. The project is intended to balance full-stack engineering and deep learning, with an initial MVP target of one to two months. This is a planning target, not a delivery guarantee.

## Approved MVP

All items below describe planned capabilities, not completed features.

| Area | Planned capability |
| --- | --- |
| Accounts | Multi-user accounts and persistent personal workspaces |
| Imports | Public GitHub repositories and local ZIP uploads; re-indexing and deletion |
| Languages | JavaScript, TypeScript, and Python |
| Exploration | Read-only file tree, syntax-highlighted source, symbols, and source navigation |
| Architecture graph | Hierarchical file/module dependencies and expandable function/class symbols |
| Semantic retrieval | Fine-tuned code encoder, symbol-level training, symbol/file-level retrieval, and lexical comparison |
| Feature tracing | Neural retrieval followed by exploration of supported structural relationships |
| Learning missions | File discovery, graph exploration, and relationship reconstruction |
| Debugging missions | AI-generated fault-localization scenarios and curated root-cause investigations |
| Organization | Repository-wide and feature-specific missions |
| Generation and assessment | LLM-first mission generation, programmatic validation, deterministic assessment |
| Learning progress | Attempts, progressive hints, independent/assisted/solution-viewed outcomes, saved resources, and repository-specific completion statistics |

### Scope boundaries

The MVP excludes private GitHub access, source editing or execution, runtime tracing, additional programming languages, collaborative workspaces, enterprise-scale monorepositories, graph neural networks, adaptive learning, gamification, and training large encoders from scratch.

The graph must distinguish statically supported relationships from semantic suggestions and unresolved references. A structural dependency path is not proof of runtime execution order; a plausible fault location is not proof of a root cause. Curated diagnosis missions require verified evidence.

### Operating constraints

The approved starting limits are:

| Resource | Approved starting MVP limit |
| --- | ---: |
| Compressed ZIP upload | 25 MB |
| Uncompressed repository | 100 MB |
| Indexed source files | 2,000 |
| Indexed source lines | 200,000 |
| Repositories per account | 5 |

These limits must be validated against actual resource usage. Exclude dependencies, build outputs, generated artifacts, binaries, and commonly secret-bearing files from indexing by default.

Development is free-first (₹0 target). Public deployment is conditional on budget, performance, and security feasibility.

## Planned technology stack

| Layer | Selected technology or approach |
| --- | --- |
| Frontend | Next.js, TypeScript |
| UI | Tailwind CSS, shadcn/ui |
| State | React local state, Context, URL state, TanStack Query for server state |
| Backend | Python, FastAPI, REST; modular monolith |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy, Alembic |
| Authentication | Managed authentication; Supabase-first |
| Authorization | Backend-enforced ownership and permission checks |
| File storage | Local filesystem in development; private object storage in production |
| Background processing | Redis, RQ; separate domain-specific job tables |
| Job updates | WebSockets, Redis Pub/Sub notifications; PostgreSQL as persistent source of truth |
| Parsing | Tree-sitter-first with language-specific extraction and constrained resolution |
| Relationship types | Containment, resolved imports, direct resolvable calls, resolvable inheritance |
| Graph persistence | PostgreSQL node/edge tables |
| Graph algorithms | Custom core algorithms with NetworkX support |
| Visualization | React Flow with Dagre layout initially |
| Source viewer | Monaco Editor, read-only |
| Vector persistence and search | pgvector; exact cosine search baseline followed by HNSW comparison |
| Retrieval | Syntax-aware symbol chunking; separate lexical and semantic search, hybrid experiments |
| Model inference | Integrated Python inference module; benchmark CPU deployment |
| Mission generation | Groq-first, GPT-OSS 20B; local Ollama alternative |
| Mission validation | Pydantic schema validation and custom deterministic correctness checks |
| Development tooling | pnpm, uv, Git, Docker Compose for local infrastructure |
| Testing | pytest, HTTPX, Vitest, React Testing Library, Playwright |
| Continuous integration | GitHub Actions |
| Managed infrastructure | Supabase-first; compute hosting selected after benchmarking |

The architectural choices are approved. Exact dependency versions, physical database migrations, complete endpoint payload schemas, encoder checkpoint selection, compute hosting, and deployment resource requirements will be finalized during their respective milestones. Provider availability, terms, limits, and compatibility must be verified before relying on them.

## Approved system design (S1–S9)

### S1 — Application architecture

Understack is a modular monolith, not a collection of microservices. The Next.js frontend communicates directly with FastAPI using HTTPS REST and authenticated WebSockets. FastAPI is organized into feature-oriented modules, with API, service/business logic, and data-access layers. Shared infrastructure provides configuration, authentication, database sessions, errors, storage, jobs and logging; it does not absorb feature-specific logic.

```mermaid
flowchart TD
    UI["Next.js / TypeScript"] -->|REST and WebSockets| API["FastAPI modular monolith"]
    AUTH["Managed authentication"] --> UI
    AUTH --> API
    API --> REPO["Repository lifecycle and source access"]
    API --> GRAPH["Analysis and graph exploration"]
    API --> SEARCH["Lexical and neural retrieval"]
    API --> LEARN["Missions and learning progress"]
    REPO --> DB[("PostgreSQL + pgvector")]
    GRAPH --> DB
    SEARCH --> DB
    LEARN --> DB
    REPO --> STORAGE["Local / private object storage"]
    API --> QUEUE["Redis + RQ"]
    QUEUE --> WORKER["Background worker"]
    WORKER --> STORAGE
    WORKER --> DB
    WORKER -->|Progress notifications| QUEUE
    SEARCH --> MODEL["Integrated encoder inference"]
    WORKER --> LLM["Groq for eligible public code / local Ollama"]
```

Proposed module boundaries: identity, repositories/source, indexing/static analysis, graph, retrieval, missions/debugging, learning progress/saved resources, and domain-specific background jobs. Each module exposes an API surface, applies business rules through its service, and accesses persistent resources through focused data-access code. The worker runs domain services asynchronously; the API and worker share domain code rather than duplicating indexing or validation logic.

Repositories are mutable resources in a personal workspace. The repository's active index generation identifies its current analysis snapshot. Repository identity does not change when its source is re-indexed or replaced.

### S2 — Persistence and repository lifecycle

Use PostgreSQL, SQLAlchemy and Alembic. Application primary keys are auto-incrementing integers. The managed auth provider's subject identifier maps to an internal user ID and is not the application primary key.

The following is the logical data model; exact column names, constraints, migration order and physical schemas will be finalized and reviewed during implementation.

| Entity / data group | Responsibility and relationships |
| --- | --- |
| Users | Internal ID, unique external auth subject, ownership of repositories, jobs and learning history |
| Repositories | Owner, source type, source reference, lifecycle status, active index generation |
| Index generations | Repository snapshot, source revision, analysis/model versions, staging/active/retired state, aggregate diagnostics |
| Source files | Generation, normalized path, language, accepted content/storage reference, line/size metadata |
| Symbols | Generation, file, kind, name, qualified identity, source range, containment context |
| Graph nodes | Directory, file and symbol identities within one generation |
| Graph edges | Source/target nodes, relationship kind, evidence occurrence and source location |
| Retrieval chunks / embeddings | File or symbol, source range, text/metadata, model version, vector, generation |
| Indexing jobs | Repository, owner, operation, status, stage, progress, retry count, error and timestamps |
| Mission-generation jobs | Repository, owner, target generation, generation scope, status, retry count, error and timestamps |
| Mission sets / missions | Repository or feature scope, generation, type, difficulty, validity, relational metadata and validated JSONB specifications |
| Curated debugging cases | Verified source fixture/revision, symptom, fault location and evidence-backed causal answer specification |
| Attempts / hint / reveal events | User, mission revision, answer/assessment, assistance and timestamps; derive outcome and statistics from events |
| Saved resources | User, repository, generation and source/graph reference; handle stale references explicitly |

Mission metadata and relationships stay relational. Flexible task-specific instructions and answer structures use versioned, validated JSONB; no unchecked LLM output is stored as an active mission. Correct answers, unrevealed hints and solution specifications stay server-side.

**Index replacement:** acquire and prepare a new generation while the old generation remains active; parse and validate the replacement; atomically activate it only after success; retire and clean up superseded index artifacts. A failed replacement cannot destroy the current active index. Requests that depend on a specific generation must detect stale or conflicting state. Historical mission/attempt records are retained across re-indexing, but affected missions become invalid for new attempts. Saved source references that no longer resolve are marked stale rather than silently pointing at unrelated code.

**Deletion:** block new access and processing for a deleting repository, coordinate active jobs and clean up its source storage, graph, embeddings and associated mission data. Retry failed cleanup safely. Do not conflate repository deletion with retaining mission history during ordinary re-indexing.

### S3 — Acquisition, normalization and job coordination

- Accept public GitHub repository URLs and ZIP uploads. GitHub imports use platform archives for the default branch only; no private-repository OAuth, checkout of arbitrary branches or running Git hooks.
- Validate canonical repository identity and archive download destinations; reject arbitrary URLs and unsafe redirects.
- Safely inspect archives before extraction, normalize relative paths and reject traversal, unsafe links, oversized inputs, excessive decompressed size, duplicate/colliding paths and other invalid archives. Do not silently truncate a repository that violates a limit.
- Apply exclusion rules for generated code, dependencies, build artifacts, binaries and commonly secret-bearing files. Persist only accepted normalized source files, not the original archive or excluded data.
- Use best-effort per-file analysis with explicit aggregate warnings. Fatal archive, storage, database or consistency failures prevent activation. Report skipped files and unresolved analysis through diagnostics rather than presenting incomplete coverage as complete.
- Keep at most one active indexing job per repository. Use bounded retries, persisted stage/status, idempotent processing and recovery for interrupted workers. Coordinate generation/deletion with the repository lifecycle.
- Keep separate indexing and mission-generation job tables, as selected in S7. Common job-management utilities can implement shared lifecycle behavior, not a unified job entity. A job's type and ID identify its progress subscription unambiguously.
- Persist job status in PostgreSQL; Redis/RQ executes background tasks and Redis Pub/Sub distributes transient status notifications. Reconnecting clients fetch the persistent snapshot and reconcile updates rather than assuming every notification arrived.

Typical indexing stages: queued → acquiring → normalizing → parsing → graph construction → embedding/index preparation (once supported) → validating → activation → completed. Failure and retry states are explicit. The initial vertical slice will only implement stages it actually supports.

### S4 — Static analysis and graph

- Use Tree-sitter first for all three supported languages, then language-specific extraction and constrained name/module resolution.
- Model directories, files, classes, functions and other supported symbols in a hierarchy. Preserve file-relative source ranges so exploration links to actual evidence.
- Resolve containment, basic imports (including supported configured aliases), direct statically resolvable calls and resolvable inheritance. Follow bounded re-exports; do not invent relationships when resolution is ambiguous.
- Persist one edge per relationship evidence occurrence. Multiple call sites can produce multiple edges between the same nodes. A visual view may aggregate edges, but the stored evidence remains distinct.
- Persist aggregate parsing/resolution diagnostics only; do not store a detailed unresolved-reference record for every occurrence.
- Use PostgreSQL node/edge tables rather than a separate graph database. Implement core traversals such as BFS/DFS and bounded path discovery with custom algorithms; use NetworkX where useful for analysis and cross-checking.
- Provide progressively bounded directory, file and symbol subgraphs, depth and relationship filters, neighborhood expansion, path discovery and source-linked edge evidence. Indicate when limits truncate a subgraph.
- Render using React Flow and Dagre initially; use a read-only Monaco source viewer. Separate layout algorithms from structural graph algorithms.

Supported static edges describe evidence in source, not runtime execution. Semantic retrieval results are suggestions, never fabricated structural edges.

### S5 — Retrieval and model lifecycle

Use multi-granularity retrieval with symbol-level training. Extract syntax-aware chunks from functions/classes or related units; use overlapping token-window fallback on oversized units. Preserve file, symbol and line-span metadata to link results to source. Evaluate code-only vs metadata-enhanced encoder inputs, and maximum aggregation from chunk to symbol/file scores vs alternatives.

Implement separate lexical and semantic search first, then compare hybrid ranking. The shared-weight bi-encoder embeds query and code to a common representation; use exact pgvector similarity as the baseline and compare HNSW, including latency, recall and resource costs. Use neural results as seeds for bounded structural exploration. Do not equate similarity scores with calibrated relevance probabilities.

One active production encoder serves inference from the Python backend/worker. Version embeddings and their generations; stage controlled re-indexing when the model changes. Never silently mix incompatible embeddings with an active query encoder. See the experimental plan for datasets, training and evaluation.

### S6 — Missions, debugging and learning

Generate mission sets on demand, with repository-wide and feature-specific scopes. An eligible LLM proposes context, objectives and candidate solutions from a bounded source/graph context. Structured output is validated using Pydantic and deterministic domain checks against the exact index generation. Invalid, unsupported, ambiguous or stale missions are rejected and regenerated within bounded limits; do not publish them if the retry budget is exhausted.

| Mission type | Objective assessment |
| --- | --- |
| File discovery | Select the validated file or one of the explicitly accepted files |
| Graph exploration | Identify validated nodes or relationships based on structural evidence |
| Relationship reconstruction | Fixed ordering of verified nodes/edges or construction of an open valid path; validate adjacency, relationship kinds and task constraints |
| AI-generated fault localization | Identify a defensible source location for a clearly hypothetical symptom, based on validated evidence; do not claim a real bug was proven |
| Curated root-cause diagnosis | Select the fault location and verified causal explanation from evidence-backed options; use a curated, licensed source fixture and known cause |

LLMs supply realistic wording/context; canonical objective instructions, answer constraints and scoring come from the mission specification. Do not trust LLM-generated free-form grading. Curated genuine diagnosis cases are separate from hypothetical localization scenarios, with reference evidence and known answers; default-branch-only GitHub import policy remains unchanged.

Users can select files, symbols, edges and paths using the exploration tools. All exploration tools are available during missions (S8 decision). Design tasks around evidence and reasoning rather than artificially hiding search or graph tools. This means independence measures *hint and solution use*, not whether a student used navigation or search.

Store attempts, progressive hint events and solution-view events. Distinguish independent completion, assisted completion and solution-viewed outcomes; avoid inflating independent success after a solution was shown. Compute completion statistics and repository-specific progress from the events. Detailed analytics can be added later from the same records, but are not required in the initial dashboard. Support saved resources and handle stale missions after index activation. Exact aggregation rules and mission schemas must be reviewed and tested before implementation.

### S7 — REST API, authentication and security

Use REST under `/api` (Sahaj approved simplifying the original versioned prefix on 30 December 2026), offset pagination with deterministic ordering and explicit limits, and asynchronous responses for indexing and mission generation. Source, graph, search and mission requests carry/check the pertinent index generation to prevent stale interactions. Responses return source-linked results, status, warnings and safe errors, not hidden answers or credentials.

The following is the planned endpoint surface (not implemented). Exact DTOs and ancillary operations will be refined with each feature. Nested paths in the exploration group are relative to `/repositories/{id}`.

| Group | Method and path | Purpose |
| --- | --- | --- |
| Identity | GET /me | Current internal user |
| Repository | GET /repositories | List owned repositories |
| Repository | GET /repositories/{id} | Status and details |
| Repository | POST /repositories/import/github | Start public GitHub import |
| Repository | POST /repositories/import/upload | Start multipart ZIP import |
| Repository | POST /repositories/{id}/reindex | Rebuild index |
| Repository | PUT /repositories/{id}/source | Replace uploaded source |
| Repository | DELETE /repositories/{id} | Delete and clean up repository |
| Exploration | GET /tree | Directory structure |
| Exploration | GET /files/{file_id} | Read source |
| Exploration | GET /files/{file_id}/symbols | File symbols |
| Graph | GET /graph/neighborhood | Bounded subgraph |
| Graph | POST /graph/path | Bounded path discovery |
| Retrieval | POST /search | Lexical, semantic or hybrid retrieval |
| Missions | POST /repositories/{id}/mission-sets | Request asynchronous generation |
| Missions | GET /repositories/{id}/missions | List mission sets/tasks |
| Missions | GET /missions/{id} | Task without hidden solution |
| Missions | POST /missions/{id}/attempts | Submit and assess |
| Missions | POST /missions/{id}/hints | Request next hint |
| Missions | POST /missions/{id}/reveal | Reveal and record solution view |
| Debugging | GET /debugging/cases | List curated cases |
| Debugging | POST /debugging/cases/{id}/start | Start a curated case |
| Learning | GET /learning/progress | Completion statistics |
| Learning | Saved-resource endpoints (DTOs TBD) | Save, list and remove references |
| Jobs | GET /indexing-jobs/{id} | Persistent indexing status |
| Jobs | GET /mission-generation-jobs/{id} | Persistent generation status |
| Realtime | POST /ws/ticket | Authenticated single-use WebSocket ticket |

The typed job paths above reconcile S7's original generic job endpoint proposal with the approved separate job tables.

Typical async request: public GitHub import returns HTTP 202 with repository ID, job type, job ID and queued state; the client fetches job status and subscribes for changes. A wrong mission answer is a successful assessment request (HTTP 200, correct=false), not an HTTP error.

Use a standardized error envelope with a stable code and actionable message. Proposed status conventions: 401 invalid/missing auth, 404 absent or inaccessible private resource, 409 stale generation/conflicting operation, 413 size limit, 422 validation error, 429 resource/rate limit, 500 unexpected failure. Use 200/201/202 for successful operations as appropriate.

Supabase-first managed authentication issues the user session token; the browser sends its bearer token to FastAPI. Validate signature, trusted issuer/audience, expiration and relevant claims using the configured provider's mechanism. Map the authenticated subject to the internal user and check ownership at every resource boundary. Never trust client-provided user IDs or use CORS as authorization. Restrict allowed frontend origins and protect private storage access.

WebSockets: obtain a short-lived, single-use ticket through authenticated REST, authenticate the connection promptly, validate allowed Origin and ownership on each typed job subscription, and use secure transport in production. Avoid URLs/logs containing credentials. On reconnect, obtain a new ticket and fetch the persisted status to recover missed transient notifications. Verify exact provider and framework behavior during implementation.

### S8 — Frontend and user experience

Use separate, cohesive feature pages within shared authenticated and repository layouts. Reuse file trees, source previews, graph components, loading/error states and navigation across pages; do not build a full browser IDE. All mission users may access normal exploration tools. The initial progress UI shows completion statistics, not advanced learning analytics.

Planned App Router page hierarchy:

```text
/                                  Landing page
/login                             Sign in
/signup                            Register
/dashboard                         Owned repositories / recent activity
/repositories/new                  GitHub or ZIP import
/repositories/[repoId]             Repository overview
  /explore                         Read-only tree and source
  /graph                           Progressive graph explorer
  /search                          Lexical / semantic / hybrid search
  /missions                        Repository and feature missions
    /[missionId]                   Mission interaction and assessment
  /settings                        Repository lifecycle actions
/debugging                         Curated cases
  /[caseId]                        Case investigation
/progress                          Completion statistics
/settings                          Account and preferences
```

State responsibilities: TanStack Query for server state, URL state for shareable resource context, local React state for component interaction, Context only for genuinely shared UI concerns, and managed authentication for session state. No Redux or Zustand required initially.

Graph uses Dagre, filters, bounded expansion, evidence and source navigation. Search exposes the three retrieval modes and source-linked results without representing similarity as confidence. Mission pages reuse resource-selection and inspection controls; show progressive hints, assessment feedback and solution reveal. Communicate index status, coverage limitations and unavailable privacy-sensitive AI features clearly.

#### Visual quality standard

Understack should look like a polished, intentionally designed developer tool (desktop-first, responsive where practical), not a generic AI-generated dashboard. Establish a shared theme and reusable design system early. Prefer light/dark themes with a coherent neutral palette, a restrained accent and semantic status colors; the exact palette and typography remain design choices to review with Sahaj.

- Align layouts and components using a consistent spacing scale; provide informative titles and previews for relevant cards.
- Use consistent neutral greys, borders, focus indicators, readable typography and sufficiently sized text; avoid tiny thin labels.
- Keep actions aligned, buttons on one line where space permits, and avoid unintended horizontal page scrolling. Graph and code canvases may have purposeful local scrolling/panning.
- Use subtle gradients, restrained theme-tinted shadows, and purposeful smooth transitions with reduced-motion support. Do not use decorative effects everywhere.
- Reserve space for async content, use dimension-matched neutral skeletons, and avoid layout jumps or suddenly appearing content.
- Explain errors and recovery actions explicitly. Provide meaningful loading, empty, partial, failed and disabled states.
- Maintain keyboard access, clear focus, contrast, accessible labels, and practical smaller-screen behavior. No requirement to create a complete mobile IDE.
- Review real screens for visual consistency during each milestone, rather than deferring all UI quality until the end.

### S9 — Implementation strategy

Approved: vertical-slice development, with the first working slice being sign-in → public GitHub import → background indexing/progress → read-only file tree and Monaco source inspection of a small Python repository. Static relationships, neural retrieval and AI missions are not required to finish that first slice; they remain required for the full MVP. Use native frontend/backend/ML development and Docker Compose for local infrastructure.

Dataset preparation may run alongside engineering work; train/evaluate/integrate at the retrieval milestones. The high-level sequence and detailed roadmap were explicitly approved by Sahaj on 29 December 2026, along with the revised assistant-led, learning-first implementation workflow.

## Deep learning and experimental plan

The research question is whether fine-tuning a code encoder can improve natural-language code retrieval for unfamiliar repositories, relative to lexical search and the original pretrained model.

- Evaluate CodeSage Small V2 and CodeT5+ 110M Embedding, then select one based on measured results.
- Use a shared-weight bi-encoder with PyTorch, Hugging Face Transformers, and a custom training loop.
- Begin with LoRA fine-tuning; investigate broader fine-tuning if results and available compute justify it.
- Use filtered CodeSearchNet Python/JavaScript pairs, curated TypeScript pairs, and Understack-specific feature/debugging relevance pairs.
- Start with in-batch negatives and experiment with filtered hard negatives.
- Preserve repository-disjoint training, validation, and test splits where appropriate; inspect overlap, licensing, and duplicate examples.
- Compare lexical (BM25 or another explicitly identified baseline), unmodified pretrained, and fine-tuned retrieval systems. Assess hybrid ranking separately, starting with reciprocal rank fusion (RRF) as a candidate.
- Train primarily in the query-to-code direction; optionally compare a symmetric objective. Compare code-only inputs with metadata-enhanced inputs.
- Use syntax-aware chunks with overlapping token-window fallback for oversized units. Compare maximum chunk-score aggregation at higher retrieval granularities with alternative aggregation methods.
- Maintain a single active production encoder and version embeddings with the model and index generation. Evaluate exact vector search first and compare HNSW only after establishing the baseline.
- Report Recall@K, MRR, NDCG@K, latency, failure cases, and performance on custom repository queries.
- Target at least 30 manually verified custom evaluation queries across five held-out repositories, alongside a benchmark evaluation.
- Preserve reproducible configurations, seeds, dataset versions, checkpoints, and results.

The MacBook Air M4 is the development environment. Small experiments and inference can use CPU or MPS where supported; larger training runs may use available hosted GPU resources. No measured accuracy improvement, training result, inference latency, or deployment success is claimed yet.

## Privacy and security

- Isolate user workspaces and enforce ownership checks on all repository-specific operations.
- Treat repository files and comments as untrusted data; validate archive paths, file counts, and decompressed size limits.
- Never execute imported code, install its dependencies, or run its build scripts.
- Protect credentials, enforce rate and resource limits, and avoid logging sensitive source content or secrets.
- Keep uploaded source code within Understack-controlled processing environments. Do not send uploaded code to Groq or any other external generative AI provider.
- Use local generative inference for uploaded code. If it cannot be hosted within budget, the public demo may omit AI-generated missions for uploads while the local installation supports them. Disclose such limitations clearly.
- Do not automatically train on user-uploaded repositories.
- Inform users of external AI processing for eligible public-source missions; exclude sensitive files and restrict source context.
- Support repository deletion, including associated source files, vectors, graph data, and mission data. Re-indexing, unlike deletion, preserves learning history and marks outdated missions invalid. Detailed cleanup retry and retention mechanics are specified when implementing the lifecycle.

## MVP acceptance criteria

A completed MVP must demonstrate:

- Account creation and authenticated, isolated personal workspaces.
- Successful public GitHub and local ZIP imports, plus graceful rejection of invalid or oversized inputs.
- Indexing and exploration of at least one representative repository in each supported language.
- Tested structural relationships and source-linked graph/search results.
- Validated, objectively assessed missions and progressive hints, including fault localization and curated root-cause diagnosis.
- Persistent repository-specific learning progress.
- Security tests for workspace isolation, archive safety, and resource limits.
- Keyboard navigation and readable core interfaces.
- Reproducible DL experiments and honest comparisons against the approved baselines.
- Accurate setup, architecture, testing, and limitation documentation.

Public deployment is desirable if feasible, but not a mandatory condition of the local functional MVP.

## Implementation roadmap

**Approval status:** Sahaj explicitly approved the complete detailed 11-milestone roadmap and revised assistant-led implementation workflow on 29 December 2026. Approval does not imply any milestone is complete. Dates and effort estimates will be updated from actual work, not imposed as deadlines.

### Milestone 1 — Project foundation

**Goal:** Establish a predictable, runnable learning and development environment.

- Review proposed monorepo boundaries (frontend, backend, ML experiments, infrastructure, documentation); agree on exact folders before scaffolding.
- Verify compatible tool versions for Next.js/TypeScript, pnpm, Python/uv and Docker Compose; initialize the frontend and FastAPI backend, configure environment-variable examples and secret exclusions.
- Start local PostgreSQL with pgvector and Redis, establish database connectivity and Alembic migrations, and configure RQ worker entry points.
- Establish API versioning, shared errors, configuration, basic structured logging and a health check. Build the theme tokens, app shell, basic reusable accessible components and loading/error patterns.
- Set up pytest/HTTPX, Vitest/React Testing Library, Playwright, lint/type checks, build scripts and initial GitHub Actions workflow. Keep deployment credentials out of CI.
- **Dependencies:** approved roadmap, local tool availability.
- **Acceptance / verification:** fresh local setup starts services, app builds, health and connectivity checks pass, minimal frontend/backend tests pass and CI checks run. Confirm no secrets are tracked.
- **Docs:** exact prerequisites, install/start/test commands, directory layout, environment variables and local infrastructure.

### Milestone 2 — Authentication and persistence

**Goal:** Establish account identity, persistent ownership and isolated application access.

- Configure managed authentication (Supabase-first), registration, login, logout and session handling; do not store users' passwords in Understack.
- Create user records with unique external subject mapping and integer IDs; establish the repository ownership schema and associated migrations.
- Implement protected FastAPI routes, token validation, owner-scoped queries, protected app routes, the dashboard shell and consistent auth errors.
- **Dependencies:** M1; auth provider and test credentials configured safely.
- **Acceptance / verification:** two test accounts sign in; users cannot access each other's resources or spoof IDs; unauthenticated/expired sessions fail safely; migration and rollback checked in development; frontend login/logout verified.
- **Docs:** authentication architecture, setup and local test strategy.

### Milestone 3 — Repository acquisition and source exploration

**Goal:** Deliver the first end-to-end vertical slice, then finish basic import/lifecycle capabilities.

- Add repository, generation, source file and indexing-job models. Implement owner-scoped repository list/detail.
- Implement GitHub default-branch archive acquisition with destination validation, size limits, archive safety, normalized accepted file storage, exclusion rules and aggregate warnings.
- Add RQ execution, one active indexing job per repository, status persistence, bounded retry/recovery and safe generation activation. Implement authenticated single-use WebSocket ticket flow and reconnect/status reconciliation.
- Build import and progress pages, tree API and file content API, and read-only Monaco exploration page. Complete the first vertical slice with a real small public Python repo.
- Add ZIP multipart import, source replacement, re-indexing, failed-replacement preservation, deletion/cleanup and repository quota checks. Design index activation so later graph/vector data can participate in the same generation boundary.
- **Dependencies:** M1–M2. Later stages extend the indexing pipeline; this milestone need not implement static analysis or embeddings.
- **Acceptance / verification:** authenticated user imports and explores a representative public Python repository; live progress/reconnect work. ZIP import and replacement succeed; malformed, oversized and path-traversal archives reject; malicious repo code is never executed; isolation, concurrent job, retry, failed re-index and deletion tests pass.
- **Docs:** import limits, lifecycle states, API examples, storage behavior and first-slice evidence.

### Milestone 4 — Static analysis and symbol extraction

**Goal:** Extract trustworthy, source-linked structures from all three supported languages.

- Install compatible Tree-sitter language grammars; inspect ASTs and build common extraction interfaces with language-specific logic.
- Extract file/module/class/function hierarchy, source ranges and symbol identities. Design fixtures and test scope/name handling.
- Resolve basic imports with configured aliases and bounded re-exports, statically resolvable calls and inheritance. Record each supported evidence occurrence and aggregate unresolved/parse diagnostics.
- Add analysis stage to indexing; expose symbol lists and warnings in the source explorer.
- **Dependencies:** M3; supported grammar availability and representative licensed test repositories.
- **Acceptance / verification:** at least one representative indexed repo per supported language; tests cover imports, aliases, direct calls, inheritance, ambiguous references, syntax failures, missing dependencies and accurate source positions. Partial analysis clearly labeled; fatal errors prevent index activation.
- **Docs:** supported patterns, unresolved cases, grammar configuration and fixture coverage.

### Milestone 5 — Graph construction and exploration

**Goal:** Convert static analysis into a useful, bounded, evidence-backed relationship explorer.

- Persist generation-scoped nodes/edges and constraints; make evidence occurrences distinct.
- Implement core traversals, incoming/outgoing neighborhoods and bounded path finding; compare against small manually verified graphs and NetworkX where useful.
- Expose graph endpoints with relationship/depth filters and truncation metadata. Render React Flow using Dagre and directory → file → symbol expansion. Add inspector, source navigation and evidence display.
- **Dependencies:** M4 and generation lifecycle from M3.
- **Acceptance / verification:** known graph fixtures match expected edges and paths; multiple evidence occurrences persist; limits, cycles and inaccessible nodes handled; source-linked graph views work without inventing relationships. Re-index tests show graph/source consistency.
- **Docs:** node/edge semantics, algorithms and complexity considerations, example graph/API, static-analysis limitations.

### Milestone 6 — Baseline retrieval

**Goal:** Establish an honest retrieval baseline before training.

- Produce source-linked syntax-aware chunks and token-window fallback; evaluate candidate inputs and aggregation on representative files.
- Set up reproducible evaluation data and environment. Compare CodeSage Small V2 and CodeT5+ 110M Embedding with the same split and metrics; select encoder using validation evidence.
- Implement shared encoder inference and versioning; persist embeddings in pgvector and establish exact similarity search. Implement a lexical baseline, separate modes and source-linked search results.
- **Dependencies:** M4–M5 for stable symbols and source/graph context; model licenses, checkpoints and compatible inference dependencies.
- **Acceptance / verification:** reproducible baseline runs with documented checkpoint/version, seeds and corpus; source ranges and ranking correctness checked; retrieval metrics and latency recorded. No claim of fine-tuned improvement.
- **Docs:** chunking, encoder comparison, lexical baseline, exact search, evaluation command and results.

### Milestone 7 — Deep learning research and fine-tuning

**Goal:** Conduct reproducible experiments on improving natural-language code retrieval.

- Start dataset preparation when practical alongside earlier engineering tasks: inspect licenses, filter CodeSearchNet Python/JavaScript, curate TypeScript and Understack feature/debugging examples, deduplicate and prevent cross-split leakage. Do not train on users' uploads.
- Construct repository-disjoint splits where appropriate, define relevance labels and build a custom held-out set of at least 30 manually verified queries across five repositories. Freeze the test set before tuning.
- Understand and implement a shared-weight bi-encoder in a custom PyTorch/Hugging Face training loop. Use query-to-code contrastive learning with in-batch negatives; train LoRA first, then evaluate filtered hard-negative experiments. Compare metadata/context augmentation, and optional symmetric or broader fine-tuning if resources permit.
- Preserve configurations, seeds, dataset IDs/splits, checkpoints, experiment metrics and failure examples. Evaluate with Recall@K, MRR, NDCG@K and latency; choose using validation, report benchmark and held-out test results transparently.
- **Dependencies:** M6 baseline and suitable local/hosted compute; dataset work may begin earlier as approved.
- **Acceptance / verification:** reproducible small training/evaluation run and documented full experiment available; leakage checks, metric sanity checks, controlled baseline comparison and honest interpretation completed. An improvement is a research goal, not a claimed or guaranteed outcome.
- **Docs:** dataset provenance, model/training architecture, loss, parameters, experiment table, limitations and reproduction commands.

### Milestone 8 — Retrieval integration and feature tracing

**Goal:** Integrate the selected trained encoder and evaluate ranking/index alternatives.

- Choose the active model based on evidence; benchmark CPU/MPS or appropriate production CPU inference. Stage versioned embedding replacement and switch active encoder/index coherently.
- Compare exact pgvector search and HNSW with measured recall/latency/resource trade-offs. Evaluate lexical, original pretrained, fine-tuned and hybrid modes (RRF candidate) and aggregation alternatives.
- Integrate source-linked search results into graph exploration via retrieved nodes and bounded structural paths; keep semantic suggestions distinct from verified edges.
- **Dependencies:** M5–M7, representative evaluation corpus.
- **Acceptance / verification:** numerical and end-to-end ranking tests; same-model query/vector compatibility and re-index rollback verified; measured trade-off documented; student can find a feature with natural language and trace supported dependencies.
- **Docs:** production model/version, model-update procedure, benchmark comparisons, search interpretation and limitations.

### Milestone 9 — Mission generation, assessment and debugging

**Goal:** Make the repository a learning environment with validated tasks.

- Design relational mission metadata, validated/versioned JSONB specs, mission-set and generation-job schemas. Build deterministic validators and assessment functions before trusting generated content.
- Implement on-demand generation for repo and feature scopes; Groq for eligible public-source requests, local Ollama for uploads, with bounded context/retries and explicit privacy/provider gates.
- Build file discovery, graph exploration and fixed/open relationship reconstruction tasks. Use canonical instructions, server-held answers and source/graph evidence.
- Develop realistic hypothetical fault localization and curated root-cause cases with known cause, location, and verified explanation selection. Use licensed fixtures with provenance, not invented real bugs.
- Add mission UI, all exploration tools, submission feedback, progressive hints and solution reveal; store attempts and assistance events separately. Reject stale or invalid missions and preserve history on re-index.
- **Dependencies:** M5 and M8, validated fixtures and provider availability.
- **Acceptance / verification:** every mission type works with objective tests; invalid LLM output, hallucinated references, incorrect paths, retry exhaustion, stale missions, answer leakage and unauthorized access are tested. Verify no uploaded source reaches external LLMs; test genuine curated causal answer separately from hypothetical fault location.
- **Docs:** specification formats, validation/assessment contract, case provenance, AI boundaries and privacy limitations.

### Milestone 10 — Learning progress and workspace completion

**Goal:** Complete coherent learning and repository management experiences.

- Derive independent, assisted and solution-viewed outcomes from attempts/hints/reveals, with simple repository-specific completion statistics. Add saved resource create/list/remove and stale-reference states.
- Connect dashboard, exploration, graph, search and missions with consistent layouts, source links, clear loading/error behavior and no lost mission context.
- Verify repository replacement, re-indexing and deletion across all generated data; ensure historical learning records persist on re-indexing and outdated missions cannot be attempted.
- Review the approved design standards using real screens: alignment, neutral theme, typography, buttons, skeletons, keyboard support, responsive overflow and actionable errors.
- **Dependencies:** M3–M9.
- **Acceptance / verification:** repeatable full user journey from import to mission completion; outcome categories do not conflate hinted/solution-viewed attempts; persistent progress and saved resources survive reload; stale/replacement/deletion behavior tested; visual/accessibility checks pass for core workflows.
- **Docs:** learning UX, progress semantics, saved resource and lifecycle behavior; real screenshots when available.

### Milestone 11 — Final verification, refinement and deployment evaluation

**Goal:** Demonstrate the complete approved local MVP and determine whether public hosting is feasible.

- Review all acceptance criteria and the coverage matrix below. Run automated unit, integration, end-to-end, type/lint/build and regression suites. Add missing critical coverage.
- Test workspace isolation, token/ticket handling, resource limits, ZIP path traversal and decompression abuse, job recovery, source/provider privacy and secret exposure. Review logging and private storage.
- Measure ingestion, graph, retrieval, inference and job performance at representative sizes. Review accessibility, keyboard navigation, loading/error states, visual consistency and browser behavior.
- Check real provider terms, free-tier availability, CPU/RAM/storage and operating costs. Deploy only if budget, privacy, security and performance requirements can be met. Clearly disclose any public-demo limitation for uploaded-source generation; retain full local support.
- Finalize runnable setup, actual architecture/API details, model reproduction, limitations, test results and demo instructions. Record failures/open limitations and do not claim full completion if requirements remain unmet.
- **Dependencies:** M1–M10; hosting decision is conditional.
- **Acceptance / verification:** complete local MVP criteria demonstrably pass, remaining failures documented and resolved or scope changes explicitly approved; measured ML results and reproducibility verified. Public deployment is a separate conditional success, not required to claim the local MVP.
- **Docs:** final README corrections, actual verification evidence, experiment results, deployment instructions if deployed, and known limitations.

### MVP coverage matrix

| Approved requirement | Milestone(s) |
| --- | --- |
| Multi-user accounts and isolated personal workspaces | M2, M3, M11 |
| Public default-branch GitHub and local ZIP imports, limits, safe source storage | M3, M11 |
| Mutable repository, reindex/replace/delete, atomic generation activation and retry/recovery | M3, M4, M5, M8, M9, M10 |
| Read-only source tree, syntax-highlighted source, evidence navigation | M3–M5, M10 |
| Python, JavaScript and TypeScript syntax/symbol/relationship support | M4, M5, M6, M11 |
| Hierarchical graph, bounded navigation, tested relationship evidence | M4, M5, M8 |
| Semantic and lexical retrieval, multi-granularity training/search, hybrid and exact/HNSW comparisons | M6–M8 |
| Neural retrieval followed by structural feature tracing | M8 |
| Repository/feature on-demand file discovery, graph and relationship tasks | M9 |
| Hypothetical fault localization and curated genuine root-cause diagnosis | M9 |
| LLM validation, deterministic assessment, all exploration tools, progressive hints | M9 |
| Persistent independent/assisted/solution-viewed outcomes, simple completion stats and saved resources | M9–M10 |
| Uploaded-source privacy, authorized public AI, no execution of imported code | M2–M3, M9, M11 |
| Benchmark and at least 30 manually verified custom queries across five held-out repos, reproducible training/results | M6–M8, M11 |
| Premium cohesive desktop-first interface, accessibility and consistent states | M1, M3–M5, M8–M11 |
| Accurate setup/architecture/test documentation and conditional public deployment | All milestones, M11 |

### Decisions intentionally left open until evidence is available

These are not invitations to restart product discovery or alter settled decisions.

| Open item | Resolve at |
| --- | --- |
| Exact dependency versions, project folder names and configuration | M1; confirm compatibility and propose structure before scaffolding |
| Physical schema, concrete DTOs, indexes and migrations | Relevant domain milestone; review before implementing |
| Detailed event aggregation / outcome precedence and stale-reference handling | M9–M10; define tests and explicit rules |
| Exact rate/time/retry bounds beyond approved starting input quotas | M3/M9, measured and security-tested |
| Exact palette, typography and motion timings | M1; design review with Sahaj |
| Encoder choice, context/aggregation/training variants, HNSW vs exact | M6–M8; measured comparisons |
| Licensed curated case selection, provider/model access and local inference capacity | M7/M9; verify before relying on them |
| Production hosting, actual operating costs and public-demo eligibility | M11; free-first, privacy and performance constraints |

## Development workflow and progress

Sahaj committed the approved system design in `b8f11ae` (Finalised docs), the updated workflow in `3cb5c26` (updated workflow stuff), and the frontend foundation in `997cf7a` (frontend scaffold). The frontend checkpoint was pushed to main. The backend foundation is implemented, verified and committed by Sahaj as `0246a47` (Initialised backend). Local Docker Compose configuration is implemented, verified and committed by Sahaj as `24cc762` (Configure postgres, pgvector and Redis). M1.5 integration source and locked dependencies are present, and 26 tests pass. Sahaj reports the worker workflow works; direct live migration/readiness evidence remains outstanding.

| Phase | State |
| --- | --- |
| Product discovery and scope | Approved |
| Technology decisions T1–T5 | Approved |
| System design S1–S9 | Approved |
| High-level milestone sequence | Approved |
| Detailed roadmap | Approved — 29 December 2026 |
| Revised assistant-led implementation workflow | Approved — 29 December 2026 |
| M1 Project foundation | In progress — M1.1–M1.4 complete; M1.5 code and tests verified, live evidence partly outstanding; pause for design discussion |
| M2–M11 | Not started |
| Final verification and deployment | Not started |

Use a monorepo with native application development and Docker Compose for local database/queue infrastructure. Work incrementally, with focused changes, tests and reviews. For each milestone, update this README or relevant documentation, record passed/failed/unrun checks and track outstanding issues. Add focused documentation (decision log, API specs, test/evaluation notes) when needed and approved; do not create redundant paperwork.

Before closing a milestone: verify applicable acceptance criteria, security boundaries, lint/type/build/test results and manual behavior; review relevant documentation, limitations and unrelated changes. Do not claim completion based only on a build or a working screenshot. Stop and discuss material changes to the approved scope/architecture rather than silently substituting a different plan.

## Learning-first collaboration

Sahaj is the product owner and retains control of consequential product and technical decisions. On 29 December 2026, Sahaj approved an assistant-led, learning-first implementation workflow, superseding the earlier user-led coding workflow. The assistant implements routine and substantive engineering work while keeping Sahaj informed and helping him understand the system.

- Explain unfamiliar concepts, alternatives, trade-offs and consequences before major decisions; ask for approval on consequential architectural, product or scope changes, not every routine implementation detail.
- The assistant handles scaffolding, configuration, application code, database migrations, infrastructure, UI, testing, debugging, ML implementation and documentation in focused increments.
- For each session, briefly explain the goal and rationale, implement the agreed changes, run applicable verification, then walk through the important code, data flows, decisions and limitations.
- Keep explanations concise for boilerplate and detailed for full-stack architecture, security, static analysis, graph algorithms, ML mathematics, training and evaluation. Use examples or optional exercises when useful, without requiring Sahaj to manually implement routine code.
- Keep Sahaj informed of progress, failures and meaningful decisions; do not silently change approved requirements or stack.
- Maintain the README, decision log, roadmap, progress tracker and known issues as the project evolves.
- Never claim a test passed, a model improved, or a deployment succeeded without evidence. Only Sahaj may commit or push.

### M1 execution sessions

| Session | Focus | Status |
| --- | --- | --- |
| M1.1 | Environment and monorepo boundaries | Complete — tools and Docker engine verified |
| M1.2 | Next.js frontend foundation | Complete — committed and pushed; monitor Turbopack issue |
| M1.3 | FastAPI backend foundation | Complete — 16 tests passed, live API verified; test-client deprecation tracked |
| M1.4 | Docker Compose infrastructure | Complete — both containers healthy and infrastructure smoke checks passed |
| M1.5 | Database, migrations and RQ worker integration | 26 tests passed; worker works per Sahaj; live migration/readiness evidence pending |
| M1.6 | Theme, app shell and reusable UI foundations | Design discussion pending; no UI implementation started |
| M1.7 | Test infrastructure and GitHub Actions | Pending |
| M1.8 | Foundation verification and setup documentation | Pending |

#### M1.1 — Environment inspection (29 December 2026)

The local repository was clean at version `b8f11ae` on `main`, matching its recorded `origin/main`. Only README.md was tracked. The following checks were performed directly on the development Mac:

| Tool / resource | Observed result | Action |
| --- | --- | --- |
| macOS / CPU | macOS 26.7.3, arm64 | Apple Silicon native development |
| Git | 2.50.1 | Available |
| Node.js | 24.18.0, arm64 | Retain Node 24; meets Next.js documented minimum |
| npm / Corepack | 11.16.0 / 0.35.0 | Available |
| pnpm | Not found on PATH | Install and verify; pin exact version at frontend initialization |
| System Python | 3.14.3 | Retain system install; propose uv-managed Python 3.12 for project dependencies |
| uv | Not found on PATH | Install and verify |
| Homebrew | Executable found at `/opt/homebrew/bin/brew` | Available for prerequisite installation |
| Docker / Compose | 29.7.2 / v5.5.0 | Clients available |
| Docker engine | Unreachable at Docker Desktop socket; desktop-linux context selected | Start Docker Desktop and recheck |

Next.js, uv, pnpm and PyTorch documentation were consulted for the runtime recommendations; full transitive dependency compatibility remains to be verified during installation. No application or ML dependency installation, container startup, test suite or model run has been attempted.

#### Prerequisite follow-up (29 December 2026)

After Sahaj installed prerequisites, pnpm 12.31.0, uv 0.14.0 and the uv-managed ARM64 Python 3.12.16 interpreter were verified directly. Docker Compose remains available; Docker engine access now returns permission denied at the Docker Desktop socket from the restricted assistant environment, so engine health is not yet independently verified. Sahaj's subsequent `docker version` output confirmed Docker Desktop 4.89.0 and Engine 29.7.2 on Linux ARM64. Assistant socket access remains restricted, but user-terminal evidence verifies the engine prerequisite. A registry lookup for Next.js failed with DNS resolution error (ENOTFOUND) in the assistant environment, but Sahaj successfully installed the frontend dependencies in his normal terminal.

#### Approved monorepo layout

```text
understack/
├── apps/
│   ├── web/            # Next.js / TypeScript frontend
│   └── api/            # FastAPI, domain modules, worker and migrations
├── ml/                 # Dataset preparation, training and evaluation
├── infra/              # Docker Compose and infrastructure configuration
├── docs/               # Focused architecture, API and experiment documentation
├── .github/workflows/  # CI
└── README.md
```

Sahaj approved this layout on 29 December 2026. Directories are created as their components are implemented, rather than committing empty placeholders. Use pnpm for the JavaScript workspace and separate uv environments/lockfiles for the backend and ML experiments so training dependencies do not bloat the backend. Model-serving integration stays within the Python application as approved; the ML directory is for research and training, not a second production service. Keep configuration examples in version control and secrets, virtual environments, generated builds, repository uploads and large training artifacts out of Git. Exact dependency pins, scripts and configuration files will be established and verified during the relevant M1 sessions.

#### M1.2 — Frontend scaffold (29 December 2026)

The initial frontend source is present under `apps/web`. This is a minimal foundation page, not the final product landing page, authenticated shell or design system.

- Root `package.json` pins pnpm 12.31.0 and Node 24; `pnpm-workspace.yaml` identifies the web package.
- Next.js 16.5.3, React and React DOM 19.3.1 are exact manifest selections. The installed and locked tooling includes TypeScript 5.9.3, Tailwind CSS and its PostCSS plugin 4.3.5, ESLint 9.39.5 and eslint-config-next 16.5.3. The frontend install succeeded and the root lockfile contains the web importer with matching dependencies. Commit the generated `pnpm-lock.yaml`.
- `src/app/layout.tsx` provides the root document layout and page metadata; `src/app/page.tsx` is the initial home route. The page uses Tailwind utilities with system fonts and no remote asset dependencies.
- Strict TypeScript, flat ESLint configuration and Tailwind/PostCSS integration are configured. The root Git ignore rules exclude secrets and generated artifacts; `apps/web/.env.example` documents the planned API base URL without introducing credentials.
- shadcn/ui, theme tokens, reusable UI and the authenticated shell remain scheduled for later sessions.

From the repository root, after prerequisites are installed:

```bash
pnpm install
pnpm lint:web
pnpm typecheck:web
pnpm build:web
pnpm dev:web
```

Open `http://localhost:3000` for the minimal frontend page.

| Verification (29 December 2026) | Result / evidence |
| --- | --- |
| Dependency installation | Passed in Sahaj's terminal; 358 packages installed and root lockfile generated; installed versions independently inspected |
| Lint (initial) | Passed with one warning (anonymous default export in PostCSS config) in Sahaj's terminal |
| Type check (initial) | Passed in Sahaj's terminal; route types generated and tsc completed |
| Production build (initial) | Passed in Sahaj's terminal; static root and not-found routes produced |
| Development server | Passed in Sahaj's terminal; started successfully and `GET / 200` recorded |
| Lint after PostCSS cleanup | Passed directly with ESLint and `--max-warnings=0` |
| Type check after cleanup | Passed directly using Next.js typegen and tsc |
| Production build after cleanup | Assistant attempt blocked by port permissions; Sahaj reran the build and it completed with static routes and build artifacts, despite an internal Turbopack task-GC panic. Monitor recurrence; no bundler change made. |
| Git ignore and secret exclusions | Checked: local environment secrets, generated Next.js artifacts, Python environments and model checkpoints ignored; environment example and lockfile not ignored |
| Dependency maintenance | pnpm reported ESLint 9.39.5 deprecated; track compatible supported upgrade in M1.7 before final foundation verification. Other newer-package notifications are not test failures; upgrades will be intentional. |
| Docker engine | Verified in Sahaj's terminal (Docker Desktop 4.89.0, Engine 29.7.2); assistant socket restriction remains |

The PostCSS cleanup only assigns the same configuration object to a named variable before exporting it; it does not alter the plugin configuration. Keep Next.js-generated `apps/web/AGENTS.md` under version control to preserve its version-specific documentation guidance and avoid recurring untracked changes. The post-cleanup build completed in Sahaj's terminal, not in the restricted environment; the internal panic is an outstanding tooling issue, to investigate if it recurs during later builds. The frontend was committed and pushed by Sahaj as `997cf7a`.

#### M1.3 — Backend foundation (30 December 2026)

An independent uv project is defined in `apps/api` with Python 3.12. Resolved and installed versions include FastAPI 0.170.3, Uvicorn 0.58.0, Pydantic 2.14.4, pydantic-settings 2.16.4, Starlette 1.11.2, pytest 9.2.0 and HTTPX 0.29.0. The generated `apps/api/uv.lock` must be committed with the backend source.

```text
apps/api/
├── app/
│   ├── main.py              # Application factory and assembly
│   ├── api/
│   │   ├── router.py        # API router
│   │   └── health.py        # Typed liveness endpoint
│   └── core/
│       ├── config.py        # Validated environment settings
│       ├── errors.py        # Shared public error contract
│       ├── logging.py       # JSON application logging
│       └── middleware.py    # Request IDs, timing and safe failure handling
├── tests/test_foundation.py # Targeted foundation smoke tests
├── .env.example
├── .python-version
├── pyproject.toml
└── uv.lock
```

- The FastAPI application factory composes routers and reusable core infrastructure; domain-specific modules will be added as their features are implemented. API files are directly under `app/api/`, with the public URL prefix `/api` defined in the router. Sahaj approved both simplifications on 30 December 2026. API version directories and versioned URLs may be introduced if concurrent API contracts actually become necessary.
- `GET /api/health` is an unauthenticated liveness check, expected to return `{"status":"ok","service":"understack-api"}`. It makes no database or queue readiness claims.
- Error responses use `{"error":{"code":"not_found","message":"The requested resource was not found.","request_id":"<uuid>"}}`. Validation failures and unexpected errors do not reflect raw input or exception messages. Explicit domain errors must use safe public messages. Framework CORS preflight rejection is separate from this JSON route-error contract.
- Each HTTP request reaching the application receives a generated `X-Request-ID`. Structured log events include the method, original router-relative route template (or an unresolved marker), status and duration, not raw paths, query strings, payloads or authorization headers. FastAPI's native tracing, metrics, logs and automatic telemetry configuration are explicitly disabled to keep observability local and controlled. Unexpected synchronous request-processing failures are reported using the exception type and correlation ID. The development command disables Uvicorn access logs to avoid duplicating raw request URLs.
- Pydantic Settings reads `apps/api/.env` and environment variables using the `UNDERSTACK_` prefix. Copy the example only when local overrides are needed. Development defaults permit the two localhost frontend origins; production defaults deny cross-origin requests unless explicitly configured and disable interactive API documentation. CORS is not authorization: token validation and ownership checks arrive in M2.
- Root scripts `pnpm dev:api` and `pnpm test:api` delegate to uv from the API project directory. The development server binds only to loopback. Full test infrastructure and CI remain scheduled for M1.7.

From the repository root:

```bash
uv sync --directory apps/api
pnpm test:api
pnpm dev:api
```

In a second terminal:

```bash
curl -i http://127.0.0.1:8000/api/health
```

Interactive API docs in development: `http://127.0.0.1:8000/docs`.

| Verification (30 December 2026) | Result / evidence |
| --- | --- |
| Python 3.12 interpreter | Verified 3.12.16; local virtual environment created |
| Python source syntax and dependency manifest | Parsed successfully using project Python |
| Git ignore rules and documentation diff | Passed; local .env, virtual environment and bytecode ignored |
| uv sync | Passed in Sahaj's terminal: 26 packages resolved, 24 installed, lockfile generated and installed versions independently inspected. Initial assistant DNS failure no longer blocks verification. |
| pytest smoke tests | Sahaj: 15 passed, one Starlette deprecation warning. Assistant rerun: 15 passed; after explicit telemetry configuration and log privacy regression test, 16 passed, same warning. |
| Live API and OpenAPI docs | Sahaj: Uvicorn startup/shutdown successful, GET /api/health returned 200, GET /api/unknown returned 404 with matching request IDs, docs and schema requests logged 200. Final post-cleanup in-process tests passed. |
| Test-client compatibility | Starlette 1.11.2 warns that the HTTPX fallback in TestClient is deprecated in favor of httpx2. Tests still pass. Evaluate the supported test-client migration in M1.7; no warning suppression or unverified dependency upgrade. |

No database, Redis, RQ, authentication, repository import, or frontend API integration is included in this session.

#### M1.4 — Local infrastructure (30 December 2026)

Use Docker Compose only for PostgreSQL and Redis during native app development. Proposed image pins verified against official image documentation: `pgvector/pgvector:1.0.0-pg17` (PostgreSQL 17 with pgvector installed) and `redis:8.12.2-alpine`. Both images successfully started in Sahaj's terminal; PostgreSQL reports 17.12 on Linux ARM64, pgvector reports 1.0.0, and Redis reports 8.12.2. These are local development infrastructure settings, not production deployment configuration.

```text
infra/
├── compose.yaml
├── .env.example
├── setup_env.py
├── check.sh
└── postgres/init/001-vector.sql
```

- Compose project name: `understack`. PostgreSQL publishes `127.0.0.1:5432` by default, Redis `127.0.0.1:6379`; host ports are configurable through `infra/.env` when necessary. Sahaj's Mac already has a native PostgreSQL listener on 5432, so his local environment overrides `POSTGRES_PORT=5433` (container port remains 5432). Do not stop the unrelated PostgreSQL service. Both are restricted to loopback and use Compose's private default network.
- `pnpm infra:setup` generates a random PostgreSQL password in ignored `infra/.env` with mode 0600. Existing configuration is preserved. The example has no password. The PostgreSQL bootstrap account is a local development administrator; production application privileges and secrets are separate decisions. Redis is unauthenticated for local-only development; do not expose it to a LAN or public network.
- Named volumes `postgres_data` and `redis_data` persist infrastructure data when containers stop or are recreated. PostgreSQL 17 mounts the data directory at `/var/lib/postgresql/data`. The read-only initialization SQL enables `vector` inside the initial database on first startup. Changing initialization environment values does not modify an existing initialized database or rotate its password.
- Redis uses append-only file persistence with once-per-second fsync and no key eviction. This reduces loss of queued work on restarts but does not guarantee zero loss; persistent job state and recovery remain PostgreSQL-backed as approved.
- Health checks probe PostgreSQL availability with `pg_isready` and Redis with `PING`. The smoke check additionally authenticates to PostgreSQL over TCP, verifies extension availability and cosine distance results, and performs isolated Redis write/read operations with a unique expiring key. It also checks the AOF and no-eviction settings.
- No database access layer, application migrations, or RQ worker is included in M1.4. Those are M1.5 tasks.

From the repository root with Docker Desktop running:

```bash
pnpm infra:setup
pnpm infra:up
pnpm infra:ps
pnpm infra:check
```

`infra:up` waits for container health checks (180-second timeout). The smoke output should include the PostgreSQL server version, pgvector version, orthogonal-vector cosine distance of 1, Redis version, and confirmation of successful Redis checks.

Inspect recent service logs with `pnpm infra:logs`. Stop and remove the project's containers/network without deleting data using `pnpm infra:down`. Restart with `pnpm infra:up`. Do not use `docker compose down -v` unless intentionally resetting and losing the project's local database and queue data.

| Verification (30 December 2026) | Result / evidence |
| --- | --- |
| Compose configuration | `docker compose config --quiet` passed; resolved service definitions checked for loopback ports, health checks, required password, named-volume mounts and read-only init script |
| Environment setup | Passed; generated ignored file with restrictive permissions, second run preserved it; actual password not printed |
| Smoke script syntax | `sh -n` passed |
| Docker startup | Passed in Sahaj's terminal after resolving the native PostgreSQL port conflict. Compose reports both containers healthy, with PostgreSQL bound to loopback port 5433 and Redis to 6379. Assistant Docker socket access remains restricted. |
| PostgreSQL, pgvector and Redis smoke checks | Passed in Sahaj's terminal: authenticated SQL connection to understack, PostgreSQL 17.12 ARM64, pgvector 1.0.0, identical/orthogonal vector cosine-distance assertions, Redis 8.12.2 PING and SET/GET, AOF enabled and noeviction policy. |
| Persistent-volume behavior | Named-volume mounts validated in Compose configuration; persistence across actual stop/recreation not yet tested. Include non-destructive persistence verification in M1.8. |

#### M1.5 — Database, migrations and worker integration (30 December 2026)

The backend now uses SQLAlchemy 2.0.59, psycopg and psycopg-binary 3.3.11, Alembic 1.20.1, redis-py 8.2.1 and RQ 3.1.0. Sahaj resolved and installed the dependencies; installed versions were independently checked against the updated `uv.lock`.

- `app/core/database.py`: declarative ORM base, synchronous PostgreSQL engine/connection pool, bounded connection/pool timeouts, stale-connection ping, hidden SQL parameters and per-request session dependency. Services explicitly commit successful writes; session close releases the connection and rolls back uncommitted work. Domain models arrive in their respective milestones.
- `app/core/infrastructure.py`: development reuses the existing ignored `infra/.env`, including the local host port 5433, without copying credentials. Explicit server-only `UNDERSTACK_DATABASE_URL` (postgresql+psycopg) and `UNDERSTACK_REDIS_URL` (redis/rediss) override development defaults. Test/production never inherit the local infrastructure file. Connections are created lazily by the driver; FastAPI's lifespan owns and closes the pool and Redis client. HTTP readiness uses short Redis timeouts with no retries; worker connections permit blocking queue reads.
- `GET /api/health` remains process liveness with no database dependency. `GET /api/ready` returns HTTP 200 and `{"status":"ready","database":"ok","redis":"ok"}` when both connections respond; otherwise it returns 503 with per-dependency `unavailable` status and no internal exception detail. This health-oriented 503 diagnostic is intentionally distinct from ordinary route-error envelopes. It tests connectivity only, not migrations, worker availability or job correctness.
- Alembic configurations reside in `apps/api/alembic.ini` and `apps/api/alembic/`. Initial revision `0001` idempotently enables the pgvector extension; the Compose bootstrap may already have created it. Downgrading this baseline removes its revision without dropping the infrastructure-owned extension. This verifies revision tracking and rollback flow, not rollback of application domain tables, which do not yet exist. Migration configuration resolves credentials from settings rather than placing them in the INI file.
- RQ worker module `app/jobs/worker.py` uses SpawnWorker for POSIX/macOS rather than unsafe fork behavior. Both producer and worker use JSONSerializer, not pickle. A private foundation-only queue `understack:foundation` runs one fixed smoke task; no endpoint exposes arbitrary task submission or repository execution. Production queue access must still be restricted; JSON alone does not make untrusted Redis writers safe. Domain-specific persistent job models and recovery remain M3/M9 work.
- `tests/test_infrastructure.py` adds isolated local-configuration, override, missing/degraded dependency, readiness and safe error checks. Live service and worker verification is separate from these tests.

From the repository root, with M1.4 containers healthy:

```bash
uv sync --directory apps/api
pnpm test:api
pnpm db:upgrade
pnpm db:current
pnpm db:history
```

For **this initial baseline only**, verify the revision rollback and restore the head before later schema migrations exist:

```bash
uv run --directory apps/api alembic downgrade base
pnpm db:current
pnpm db:upgrade
pnpm db:current
```

The initial head should be `0001`; after the baseline downgrade the current revision should be empty, and re-upgrade should restore `0001`. Do not reuse downgrade-to-base casually once domain tables exist.

Start the API in one terminal (`pnpm dev:api`) and check connectivity from another:

```bash
curl -i http://127.0.0.1:8000/api/health
curl -i http://127.0.0.1:8000/api/ready
```

Start the worker in another terminal (`pnpm worker:api`); while it is running, enqueue a private smoke task and wait for its result:

```bash
pnpm worker:smoke
```

Expected message: `RQ smoke job finished successfully.` The queue smoke job has a bounded timeout and short-lived result/failure records. Stop the API and worker with Ctrl+C when done; infrastructure can remain running.

| Verification (30 December 2026) | Result / evidence |
| --- | --- |
| Python source, TOML and JSON manifest syntax | Passed static parsing |
| Dependency installation | Sahaj installed dependencies successfully; installed SQLAlchemy, psycopg, binary driver, Alembic, Redis and RQ versions match the updated lockfile. |
| Automated backend suite | Assistant verified 26 passed, one existing Starlette TestClient deprecation warning. |
| Alembic baseline upgrade/downgrade/re-upgrade | Offline upgrade SQL generated successfully, including Alembic revision tracking and pgvector extension. Live current-revision probe blocked by sandbox TCP permissions; exact upgrade/downgrade output not supplied. |
| Real API readiness and database/Redis connectivity | Confirmed development configuration points to 127.0.0.1:5433 and Docker listens on 5433/6379. Assistant in-process readiness returned 503 because sandbox TCP connections to both ports are denied (Operation not permitted). Actual user-terminal readiness output not supplied. |
| Independent RQ worker and actual job completion | Sahaj reports the worker workflow works after running from the project root; detailed result output not supplied. |

### Git ownership — mandatory

Only Sahaj may create Git commits or push to remotes. The assistant must never run a Git commit or push on its own. Instead, it will explain the proposed change, provide the exact commands and suggested commit message, and allow Sahaj to execute them.

## Current status

The repository contains project documentation, verified Next.js and FastAPI foundations, smoke tests, verified local PostgreSQL/pgvector and Redis infrastructure, and application database, migration and worker integration code with resolved dependencies. All 26 automated tests pass. Live M1.5 evidence is partly outstanding as recorded above. Authentication, repository lifecycle, model training and full test infrastructure are not implemented yet.

**Next step:** Sahaj commits the M1.5 checkpoint. Pause before M1.6 implementation to discuss visual direction, theme, typography, and reusable UI architecture with Sahaj. Record the remaining live checks before final foundation verification. Do not restart discovery, reopen approved S1–S9 decisions, or perform Git commits/pushes on Sahaj’s behalf.
