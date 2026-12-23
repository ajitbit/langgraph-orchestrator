# Architect-Level Interview Guide: LangGraph Multi-Agent Orchestrator

## Executive summary

This project demonstrates a stateful, graph-based multi-agent workflow built with LangGraph. It separates orchestration, context analysis, code generation, debugging, human review, and completion into standalone Python packages.

The current repository is primarily an orchestration and human-in-the-loop **prototype**. It demonstrates routing, shared state, persistent execution, interrupts, resume, Docker packaging, and standalone agent modules. It is not yet a production coding agent: the agents do not call an LLM to reason or generate code, and provider variables are currently configuration metadata rather than a wired model provider.

## Problem statement

The system automates a software task lifecycle:

1. Accept a task and repository path.
2. Analyze repository context and create a plan.
3. Pause for human review.
4. Generate artifacts.
5. Perform syntax validation.
6. Route back to orchestration based on review and debug state.
7. Complete or continue work.

## Logical architecture

```mermaid
flowchart LR
    U[User / CLI / Container] --> O[Orchestrator Agent]
    O -->|No plan| C[Context Agent]
    C --> R[Reviewer Agent]
    R -->|Interrupt / resume| O
    O -->|Approved and debug successful| F[Final Gate]
    O -->|Approved route to code| CODE[Code Agent]
    CODE --> D[Debug Agent]
    D -->|No errors| O
    D -->|Errors| O
    O -->|Debug errors| CODE
```

The graph definition is the controlling architecture:

- `orchestrator_agent` is the entry point and routing gate.
- `context_agent` inspects codebase paths and creates a fixed plan.
- `reviewer_agent` uses LangGraph `interrupt()` and resumes from `Command(resume=...)`.
- `code_agent` writes the generated project skeleton.
- `debug_agent` validates generated Python syntax with `py_compile`.
- `final_gate` marks/report the completion state.

Standalone folders under `agents/` provide module boundaries, while `langgraph_orchestrator.py` owns graph composition.

## Runtime flow

```mermaid
sequenceDiagram
    participant User
    participant Runner
    participant Graph
    participant Context
    participant Reviewer
    participant Code
    participant Debug
    participant Orchestrator

    User->>Runner: task, repository, approval mode
    Runner->>Graph: stream initial state
    Graph->>Orchestrator: route
    Orchestrator->>Context: no plan
    Context->>Reviewer: plan and state
    Reviewer-->>Graph: interrupt(payload) or auto-approval
    Graph-->>Runner: interrupt event
    Runner->>Graph: Command(resume=response)
    Graph->>Orchestrator: resumed state
    Orchestrator->>Code: approved
    Code->>Debug: generated files
    Debug->>Orchestrator: errors or success
    Orchestrator->>Graph: final_gate
```

## State and checkpoint model

`OrchestratorState` is a `TypedDict` containing task, repository, plan, generated file content, debug errors, review status, completion status, next route, feedback, and approval mode.

`InMemorySaver` supplies thread checkpoints for interrupts/resumes. The thread ID identifies a workflow session. InMemorySaver is suitable for development or a single process. It is not durable across restarts and is not a distributed or multi-instance solution.

The runner uses `compiled.stream(..., version="v2")`, captures interrupt events, prints the review payload, and resumes with `Command(resume=...)`.

## Human-in-the-loop design

The reviewer is intentional rather than an ordinary blocking prompt:

- `interrupt(payload)` pauses graph execution.
- A checkpointer preserves resumable state.
- `Command(resume=...)` supplies the human response.
- `y`/`yes` means approval; other values request revisions.
- `--auto-approve` bypasses interactive review for automation.

This is a useful pattern for high-risk actions, generated code approval, deployment gates, or policy decisions.

## Deployment view

```mermaid
flowchart LR
    DEV[Developer workstation] --> PKG[Python wheel / sdist]
    DEV --> IMG[Docker image]
    IMG --> DC[Docker Compose]
    DC --> RUN[CLI container]
    RUN --> OUT[generated volume]
    RUN --> API[LLM provider API, future integration]
```

The Docker image is CLI-oriented rather than an HTTP service. Docker Compose loads environment variables and mounts `./generated` for persistence. Packaging uses `pyproject.toml` and exposes `langgraph-orchestrator`.

## Architectural tradeoffs

### Strengths

- Graph topology makes routing explicit.
- Standalone packages support ownership and test boundaries.
- Typed shared state gives a common contract.
- Interrupt/resume provides a real human approval boundary.
- Checkpointing decouples pause/resume from an interactive `input()` call.
- Docker and Python packaging support repeatable execution.

### Current limitations

- No LLM SDK/model client is instantiated.
- `LANGGRAPH_PROVIDER`, `LANGGRAPH_MODEL`, and API keys do not currently activate an agent model.
- Context and plan logic are fixed rather than repository-aware or task-driven.
- Code generation writes a fixed skeleton rather than implementing the requested task.
- Debugging checks Python syntax only.
- Generated-file `generated_files` values are not stored consistently across the real graph route.
- The graph is process-local and uses in-memory checkpoints.
- The CLI has no stable API or durable job lifecycle.
- Generated output and build artifacts in Git require repository hygiene work.
- Secrets should never be passed through CLI flags or committed to source; environment/secret stores are preferred.

## Production target architecture

For production, evolve this prototype into:

1. Provider-neutral model adapter (OpenAI, Anthropic, Azure OpenAI, or local model).
2. Structured tool interfaces for repository search, file reads, patches, tests, and command execution.
3. Task-aware Context Agent producing plans in a validated schema.
4. Code Agent producing and applying patches rather than fixed stubs.
5. A test/lint/type-check execution pipeline in Debug/Validation Agent.
6. Durable Postgres or Redis checkpointer for multi-instance execution.
7. API/job control plane for start, status, interrupt, resume, cancel, and audit.
8. Object storage or workspace volume for artifacts.
9. Authorization and policy gates for tools and human approvals.
10. Observability: trace IDs, node timings, token usage, tool audit, state diffs, and cost.

## Security and governance

- Keep API keys in a secret manager or runtime environment.
- Use least-privilege tool permissions.
- Restrict shell/filesystem access and validate patch targets.
- Separate review approval identity and action authorization.
- Encrypt checkpoints and redact sensitive state.
- Record immutable audit events for prompt, model, tool, approval, and generated output.
- Add repository allow/deny rules and resource limits before autonomous execution.

## Interview questions and strong answers

**Why LangGraph instead of a simple controller loop?**

LangGraph makes control flow, state transitions, and interrupt/resume semantics explicit and inspectable. It is a better fit than ad-hoc orchestration when workflows are stateful and need pause/resume or conditional routing.

**Why not only `input()` for review?**

`input()` couples human interaction to process lifetime. LangGraph `interrupt()` plus checkpointing preserves graph state and supports a resume request separate from the pausing process.

**How would you scale it?**

Replace `InMemorySaver` with durable shared checkpoint storage, run stateless workers/API instances, isolate repository workspaces, make job IDs and thread IDs persistent, and add an asynchronous queue for expensive agent work.

**How do you prevent agents from acting destructively?**

Treat tool calls as privileged actions, constrain paths and commands, require patch review/approval, sandbox execution, and add policy and dry-run modes.

**How do you evaluate quality?**

Use task fixtures, repository fixtures, unit/integration tests, syntax/lint/type checks, patch success rate, reviewer acceptance, retries, cost, latency, and trace replay.

**What would you change first for production?**

First wire a real model/provider adapter and repository tools, then durable checkpoints, then an API and observability/security boundary. The reviewer and graph skeleton are useful, but model/tool integration and persistence are prerequisites for a real system.
