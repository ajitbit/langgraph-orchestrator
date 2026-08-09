from __future__ import annotations

from langgraph.runtime import Runtime

from ..shared import OrchestratorContext, OrchestratorState, inspect_codebase


def context_agent(state: OrchestratorState, runtime: Runtime[OrchestratorContext]) -> OrchestratorState:
    task_description = state.get("task_description") or "Build a LangGraph multi-agent orchestrator workflow."
    repo_path = state.get("codebase_path") or runtime.context.get("repo_path")
    print("[Context Agent] Reading the request and analyzing the codebase context.")
    codebase_summary = inspect_codebase(repo_path)
    print(f"[Context Agent] Codebase summary:\n{codebase_summary}")

    plan = [
        "Analyze the task description and available repository.",
        "Design the LangGraph workflow for Orchestrator, Context, Reviewer, Code, and Debug agents.",
        "Generate the orchestrator implementation and agent stubs.",
        "Run code validation to catch syntax and compile-time issues.",
        "Route the workflow through the Reviewer Agent for human approval.",
    ]

    return {
        "plan": plan,
        "review_approved": False,
        "debug_errors": [],
        "next_step": "reviewer_agent",
    }
