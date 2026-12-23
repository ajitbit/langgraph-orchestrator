# Developer-Level Guide: LangGraph Multi-Agent Orchestrator

## Purpose

This guide explains how the current repository works, how to run and test it, where to change behavior, and how to extend it safely.

## Repository map

| Path | Responsibility |
| --- | --- |
| `langgraph_orchestrator.py` | CLI, environment loading, graph composition, stream handling, interrupt/resume loop |
| `agents/shared.py` | Shared `TypedDict` state/context and codebase file listing |
| `agents/orchestrator/` | Routing and final completion gate |
| `agents/context/` | Repository/request context and fixed plan |
| `agents/reviewer/` | Human approval interrupt and resume response |
| `agents/code/` | Generated skeleton/file writing |
| `agents/debug/` | Python syntax validation |
| `Dockerfile` | CLI container image |
| `docker-compose.yml` | Container orchestration example |
| `pyproject.toml` | Package metadata and console entry point |
| `generated/` | Runtime output and generated project skeleton |

## Current behavior

The implementation does not contain a model call. The agents are deterministic Python functions.

- Context Agent always returns the same five-step plan.
- Code Agent always creates fixed stubs and a README.
- Debug Agent runs `py_compile` over `.py` files under `generated/`.
- Reviewer Agent is interactive or auto-approved.
- Environment provider/model values are read/set but are not used to create an OpenAI or Anthropic client.

Review this distinction in architecture discussions: **LangGraph provider/model variables do not automatically select or run a model.** Application code must instantiate and invoke a supported model integration.

## Graph structure

The graph is built in `build_langgraph_workflow()`:

```text
entry -> orchestrator_agent

context_agent -> reviewer_agent
reviewer_agent -> orchestrator_agent
code_agent -> debug_agent
debug_agent -> orchestrator_agent

orchestrator_agent:
  next_step=context_agent -> context_agent
  next_step=code_agent -> code_agent
  next_step=final_gate -> final_gate

final_gate is the graph finish point
```

The graph edges mean code execution does not run unconditionally:

- Orchestrator routes to Context when no plan exists.
- Context always routes to Reviewer.
- Reviewer resumes to Orchestrator, which routes to Code or finalization according to state.
- Code routes to Debug.
- Debug routes back to Orchestrator.

## Shared state

`OrchestratorState` is `TypedDict, total=False`, so missing keys are allowed. Important fields:

| Field | Meaning |
| --- | --- |
| `task_description` | User task |
| `codebase_path` | Repository path |
| `plan` | Ordered plan strings |
| `generated_files` | Map of output paths to content |
| `debug_errors` | Syntax validation errors |
| `review_approved` | Human/automatic approval status |
| `task_complete` | Completion gate status |
| `next_step` | Routing hint used by Orchestrator |
| `human_feedback` | Approval or revision text |
| `auto_approve` | Skip interactive reviewer |

Missing-key tolerance is useful for a prototype but should be accompanied by validators or a required-state schema in production.

## Stream and interrupt loop

`run_workflow()`:

1. Loads `.env`.
2. Applies CLI provider/model overrides.
3. Builds and compiles the graph.
4. Creates a unique thread/config.
5. Streams initial input.
6. Captures an interrupt event.
7. Prompts or auto-approves.
8. Streams again with `Command(resume=...)`.
9. Returns the accumulated state when no interrupt remains.

The stream event handling flattens node update payloads into `last_state`. This is runner logic specific to the stream format and should be covered by tests.

## Setup

Recommended:

```powershell
cd C:\Users\hp\CodeGPT\multi-agent-orchestrator-langgraph
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Windows PowerShell, activation is:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Run locally

Auto-approved:

```powershell
python .\langgraph_orchestrator.py --auto-approve
```

Interactive:

```powershell
python .\langgraph_orchestrator.py
```

Custom task/repository:

```powershell
python .\langgraph_orchestrator.py --task "Create a sample module" --repo . --auto-approve
```

Environment file:

```powershell
python .\langgraph_orchestrator.py --env-file .env --auto-approve
```

CLI flags for provider/model and keys exist, but do not create model behavior until provider SDK integration is implemented.

## Docker

Build:

```powershell
docker build -t langgraph-orchestrator .
```

Run:

```powershell
docker run --rm --env-file .env langgraph-orchestrator --auto-approve
```

Compose:

```powershell
docker compose up --build
docker compose down
```

The Compose file mounts `./generated` and loads `.env`. Never bake a real `.env` or secret into the image.

## Package

Build:

```powershell
python -m pip install --upgrade build
python -m build
```

Install:

```powershell
python -m pip install dist\langgraph_orchestrator-0.1.0-py3-none-any.whl
langgraph-orchestrator --auto-approve
```

The console entry point is declared in `pyproject.toml`.

## Testing strategy

There is currently no test suite in the repository. Minimum tests to add:

1. Graph construction and node/edge names.
2. Initial state routes to Context.
3. Context produces the expected plan shape.
4. Reviewer interrupt payload/resume approval and revision.
5. `Command(resume=...)` completes or revises correctly.
6. Code Agent creates all declared files.
7. Debug Agent returns no errors for valid Python and errors for invalid Python.
8. Orchestrator routes on approval, errors, and completion.
9. Stream runner handles `updates`, `values`, interrupts, and completion.
10. Environment loading and CLI overrides without leaking secrets.

Suggested layout:

```text
tests/
  test_graph.py
  test_agents.py
  test_interrupt_resume.py
  test_packaging.py
```

Use temporary directories and monkeypatch the working directory where appropriate so tests do not modify repository `generated/`.

Example manual smoke test:

```powershell
python -m py_compile langgraph_orchestrator.py
python .\langgraph_orchestrator.py --auto-approve
```

The `.env`-based model variables are not required for this deterministic smoke test.

## Extending with a real LLM

Do not add a provider call directly to every agent. Prefer a shared model adapter:

```text
agents/model.py
  ModelAdapter
    generate(prompt, structured_output)
```

Implement provider-specific packages behind that interface and choose one in configuration. Each agent should receive only the model/tool capabilities it needs.

Suggested boundaries:

- Context: model call + repository search tools.
- Code: model call + workspace read/patch tools.
- Debug: deterministic test/lint/type-check tools plus model-assisted diagnosis.
- Reviewer: no autonomous model execution; human approval.
- Orchestrator: deterministic routing where possible.

For structured outputs, use Pydantic or TypedDict validation; do not rely on unvalidated natural-language parsing.

## Extending repository tools

Before a real coding agent can implement arbitrary tasks:

- Replace fixed plan and fixed files.
- Add scoped repository read/search tools.
- Add patch application and diff generation.
- Add test/lint/type-check tools.
- Sandbox shell execution.
- Resolve paths beneath an allowed workspace.
- Prevent `.git`, secret, and output escapes.
- Add per-request workspace or container isolation.

## Interrupt/resume example

Conceptually:

```python
response = interrupt({
    "plan": plan,
    "generated_files": generated_files,
})
```

To resume:

```python
compiled.stream(
    Command(resume=user_response),
    config=config,
    context=context,
)
```

For revision feedback, return a routing hint that creates a clear loop back to context/planning. Avoid unbounded retries; add maximum iteration or human escalation limits.

## Known implementation pitfalls

### Graph and state

- Conditional routing depends on the `next_step` key.
- Returning `state` from the final gate in a typed graph may merge full state differently from a partial update.
- `debug_errors=[]` is falsy and can be treated as success.
- `review_approved=False` is not the same as a missing/unknown key.

### Stream handling

- Stream formats and event shapes can change by LangGraph version.
- Interrupt events should be detected and handled from the installed SDK, with version-pinned dependencies.
- Flattening every nested update may overwrite fields; it should be based on the precise event contract.

### File system

- Code Agent writes relative to the process working directory, not necessarily the repository argument.
- Docker output is `/app/generated`.
- Local runs use the shell working directory.
- Absolute repository path and output path should be explicit configuration.

### Dependencies

- `langgraph>=1.2.10` is not fully pinned, so a future upgrade can change behavior.
- Lock/constraints are recommended for reproducible builds.

## Repository hygiene

The `.gitignore` excludes `.env`, virtual environments, generated output, and bytecode. Build and egg-info output should normally not be tracked unless there is a release requirement. Remove cached secrets from Git history and rotate any exposed key.

## Interview-ready developer summary

"I built a LangGraph CLI that composes standalone agents behind shared state and a human review interrupt. The runner uses an in-memory checkpointer and stream/resume loop. The repository demonstrates graph routing, standalone agent modules, code generation, syntax validation, Docker packaging, and package entry-point generation. Its current limitation is that it is deterministic and does not yet integrate an LLM; I would add a model adapter, repository tools, durable checkpoints, tests, and an API/job control plane for production."
