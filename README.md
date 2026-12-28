# Understack

> Go beneath the code.

Understack is a developer-education platform for students and aspiring software engineers who want to learn how to navigate, understand, and investigate real software repositories. It combines interactive repository exploration, semantic code retrieval, feature tracing, and objectively assessed learning missions.

**Project status:** Product discovery and foundational technology selection approved. System design, implementation, training, and deployment have not started.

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
| Semantic retrieval | Fine-tuned code encoder, symbol-level training, file-level results, and lexical comparison |
| Feature tracing | Neural retrieval followed by exploration of supported structural relationships |
| Learning missions | File discovery, graph exploration, and relationship reconstruction |
| Debugging missions | AI-generated fault-localization scenarios and curated root-cause investigations |
| Organization | Repository-wide and feature-specific missions |
| Generation and assessment | LLM-first mission generation, programmatic validation, deterministic assessment |
| Learning progress | Attempts, hints, independent/assisted completion, saved resources, and repository-specific progress |

### Scope boundaries

The MVP excludes private GitHub access, source editing or execution, runtime tracing, additional programming languages, collaborative workspaces, enterprise-scale monorepositories, graph neural networks, adaptive learning, gamification, and training large encoders from scratch.

The graph must distinguish statically supported relationships from semantic suggestions and unresolved references. A structural dependency path is not proof of runtime execution order; a plausible fault location is not proof of a root cause. Curated diagnosis missions require verified evidence.

### Operating constraints

The approved starting limits are:

| Resource | Proposed MVP limit |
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
| State | React local state, TanStack Query for server state |
| Backend | Python, FastAPI, REST; modular monolith |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy, Alembic |
| Authentication | Managed authentication; Supabase-first |
| Authorization | Backend-enforced ownership and permission checks |
| File storage | Local filesystem in development; private object storage in production |
| Background processing | Redis, RQ |
| Parsing | Tree-sitter-first with language-specific extraction and constrained resolution |
| Relationship types | Containment, resolved imports, direct resolvable calls, resolvable inheritance |
| Graph persistence | PostgreSQL node/edge tables |
| Graph algorithms | Custom core algorithms with NetworkX support |
| Visualization | React Flow |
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

The actual model checkpoint, hosting configuration, dependency versions, database schema, API contracts, layout algorithm, and deployment resource requirements are not finalized. Provider availability, terms, limits, and compatibility must be checked before deployment.

## Deep learning and experimental plan

The research question is whether fine-tuning a code encoder can improve natural-language code retrieval for unfamiliar repositories, relative to lexical search and the original pretrained model.

- Evaluate CodeSage Small V2 and CodeT5+ 110M Embedding, then select one based on measured results.
- Use a shared-weight bi-encoder with PyTorch, Hugging Face Transformers, and a custom training loop.
- Begin with LoRA fine-tuning; investigate broader fine-tuning if results and available compute justify it.
- Use filtered CodeSearchNet Python/JavaScript pairs, curated TypeScript pairs, and Understack-specific feature/debugging relevance pairs.
- Start with in-batch negatives and experiment with filtered hard negatives.
- Preserve repository-disjoint training, validation, and test splits where appropriate; inspect overlap, licensing, and duplicate examples.
- Compare lexical (BM25 or another explicitly identified baseline), unmodified pretrained, and fine-tuned retrieval systems. Assess hybrid ranking separately.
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
- Support repository deletion, including associated source files, vectors, graph data, and mission data; specify retention and deletion behavior during system design.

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

## Development workflow

The project will use a monorepo with native application development and Docker Compose for local database and queue infrastructure. Major features will use focused branches, tests, reviews, and incremental integration.

The planned phases are:

1. **Product discovery and MVP approval** — complete.
2. **Foundational technical stack selection** — complete; experiment-dependent and hosting choices remain open.
3. **System design** — next; define modules, entities, APIs, pipelines, permissions, and screens.
4. **Implementation roadmap** — await approval; map requirements to ordered milestones, hands-on tasks, tests, and acceptance criteria.
5. **Implementation** — not started; proceed incrementally after design and roadmap approval.
6. **Final verification and deployment evaluation** — not started.

## Learning-first collaboration

Sahaj is the product owner and lead developer. The assistant serves as a technical and product mentor, not an autonomous implementation agent.

- Explain unfamiliar concepts, alternatives, trade-offs, and consequences before major decisions.
- Ask for approval before consequential choices and record approved, rejected, superseded, and open decisions.
- Work in small, understandable tasks. Sahaj should implement, run, debug, test, and explain important components.
- Provide targeted examples, hints, reviews, and corrections rather than silently delivering large implementations.
- Begin no application implementation before explicit approval of the system design and roadmap.
- For every implementation session, state the goal, explain the concept, assign a manageable task, verify actual results, and identify the next step.
- Maintain the README, decision log, roadmap, progress tracker, and known issues as the project evolves.
- Never claim a test passed, a model improved, or a deployment succeeded without evidence.

### Git ownership — mandatory

Only Sahaj may create Git commits or push to remotes. The assistant must never run a Git commit or push on its own. Instead, it will explain the proposed change, provide the exact commands and suggested commit message, and allow Sahaj to execute them.

## Current status

This repository contains the initial project documentation only. No application dependencies, source code, infrastructure, models, or test suites exist yet.

**Next step:** approve the system design before creating the implementation roadmap.
