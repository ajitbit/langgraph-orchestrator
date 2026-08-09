# LangGraph Multi-Agent Orchestrator

This repository contains a LangGraph implementation of the requested multi-agent orchestration architecture.

Agents are implemented as standalone packages under `agents/`:

- **Orchestrator Agent**: entry point and final checkpoint. Routes the task through the workflow and decides when the work is complete.
- **Context Agent**: inspects the user request and available codebase, then constructs a step-by-step plan.
- **Reviewer Agent**: pauses workflow by calling LangGraph `interrupt()` and waits for human feedback to resume.
- **Code Agent**: generates the actual code artifacts for the current plan and writes multi-file output.
- **Debug Agent**: validates generated files for syntax errors and routes failures back into the workflow.

## Running the workflow

1. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

2. Create a `.env` file in the project root if you want to configure the LLM provider and API keys from a file.

Example `.env` content:

```bash
OPENAI_API_KEY=sk-...
LANGGRAPH_PROVIDER=openai
LANGGRAPH_MODEL=gpt-4o-mini
```

If you prefer, start from `.env.example` and rename it to `.env`.

3. Run the workflow:

```bash
python langgraph_orchestrator.py --task "Implement a LangGraph orchestrator" --repo .
```

4. When prompted by the Reviewer Agent, approve the plan and generated artifacts or request revisions.

For automated runs, use:

```bash
python langgraph_orchestrator.py --task "Implement a LangGraph orchestrator" --repo . --auto-approve
```

You can override or bypass `.env` variables with command-line flags:

```bash
python langgraph_orchestrator.py --env-file .env --provider openai --model gpt-4o-mini --openai-key sk-...
```

## Output

Generated artifacts are written to the `generated/` directory.

## Docker with Docker Desktop

This project can also be run as a Docker container using Docker Desktop.

1. Build the image:

```powershell
docker build -t langgraph-orchestrator .
```

2. Run the container with environment variables for your model provider:

```powershell
docker run --rm -it -e OPENAI_API_KEY=sk-... -e LANGGRAPH_PROVIDER=openai -e LANGGRAPH_MODEL=gpt-4o-mini langgraph-orchestrator --auto-approve
```

3. For Anthropic / Claude:

```powershell
docker run --rm -it -e ANTHROPIC_API_KEY=... -e LANGGRAPH_PROVIDER=anthropic -e LANGGRAPH_MODEL=claude-3.0 langgraph-orchestrator --auto-approve
```

4. To preserve generated files across runs, mount the repository's generated folder as a volume:

```powershell
docker run --rm -it -v ${PWD}\generated:/app/generated --env-file .env langgraph-orchestrator --auto-approve
```

## Docker Compose

You can also run the application with Docker Compose.

1. Build and start the container:

```powershell
docker compose up --build
```

2. Stop it with:

```powershell
docker compose down
```

## Packaging

This project can be built as a Python package and installed locally.

1. Install build tools:

```powershell
python -m pip install --upgrade build
```

2. Build the package:

```powershell
python -m build
```

3. Install the generated wheel:

```powershell
pip install dist\langgraph_orchestrator-0.1.0-py3-none-any.whl
```

4. Run the installed CLI:

```powershell
langgraph-orchestrator --task "Implement a LangGraph orchestrator" --repo . --auto-approve
```

## Deployment

This is a plain Python package and can be deployed wherever a Python runtime is available.

- For a local server or VM: clone the repository, create a virtual environment, install the package, configure `.env`, then run `langgraph-orchestrator`.
- For Docker: package the repo into an image, copy `.env` or set environment variables at runtime, and run the CLI as the container entrypoint.
- For cloud VMs / containers: use the same approach, and make sure your LLM provider credentials are available as environment variables or via the `.env` file.

Example deployment workflow:

1. Clone the repo on the target machine.
2. Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install the package locally:

```powershell
pip install .
```

4. Create `.env` with keys and provider settings.
5. Run the orchestrator:

```powershell
langgraph-orchestrator --task "Build the workflow" --repo . --auto-approve
```
