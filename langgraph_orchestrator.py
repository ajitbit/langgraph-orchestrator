from __future__ import annotations

import argparse
import json
import os
import uuid
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph
from langgraph.types import Command

from agents.code import code_agent
from agents.context import context_agent
from agents.debug import debug_agent
from agents.orchestrator import final_gate, orchestrator_agent
from agents.reviewer import reviewer_agent
from agents.shared import OrchestratorContext, OrchestratorState

def load_env_file(env_path: str) -> None:
    if not os.path.isfile(env_path):
        return

    with open(env_path, encoding="utf-8") as env_file:
        for line in env_file:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "=" not in stripped:
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


def apply_provider_override(provider: str | None, model: str | None) -> None:
    if provider:
        os.environ["LANGGRAPH_PROVIDER"] = provider
    if model:
        os.environ["LANGGRAPH_MODEL"] = model


def build_langgraph_workflow() -> StateGraph[OrchestratorState, OrchestratorContext, OrchestratorState, OrchestratorState]:
    graph = StateGraph(state_schema=OrchestratorState, context_schema=OrchestratorContext)
    graph.add_node("orchestrator_agent", orchestrator_agent)
    graph.add_node("context_agent", context_agent)
    graph.add_node("reviewer_agent", reviewer_agent)
    graph.add_node("code_agent", code_agent)
    graph.add_node("debug_agent", debug_agent)
    graph.add_node("final_gate", final_gate)

    graph.set_entry_point("orchestrator_agent")
    graph.add_edge("context_agent", "reviewer_agent")
    graph.add_edge("reviewer_agent", "orchestrator_agent")
    graph.add_edge("code_agent", "debug_agent")
    graph.add_edge("debug_agent", "orchestrator_agent")

    graph.add_conditional_edges(
        "orchestrator_agent",
        lambda state: state.get("next_step", "context_agent"),
        path_map={
            "context_agent": "context_agent",
            "code_agent": "code_agent",
            "final_gate": "final_gate",
        },
    )

    graph.set_finish_point("final_gate")
    return graph


def run_workflow(
    task: str,
    repo: str,
    auto_approve: bool,
    env_file: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    openai_key: str | None = None,
    anthropic_key: str | None = None,
) -> OrchestratorState | None:
    if env_file:
        load_env_file(env_file)
    apply_provider_override(provider, model)
    if openai_key:
        os.environ["OPENAI_API_KEY"] = openai_key
    if anthropic_key:
        os.environ["ANTHROPIC_API_KEY"] = anthropic_key

    graph = build_langgraph_workflow()
    compiled = graph.compile(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    context = {"repo_path": repo}

    current_input: Any = {
        "task_description": task,
        "codebase_path": repo,
        "auto_approve": auto_approve,
    }

    while True:
        last_state: OrchestratorState | None = None
        interrupt_value = None

        for event in compiled.stream(
           current_input,
           config=config,
           context=context,
           version="v2",
        ):
           if isinstance(event, dict) and event.get("type") in ("values", "updates"):
               event_data = event["data"]
               flattened_state = {}
               for node_state in event_data.values():
                   if isinstance(node_state, dict):
                       flattened_state.update(node_state)
               last_state = {**(last_state or {}), **flattened_state}
               interrupts = event.get("interrupts", ())
               if interrupts:
                   interrupt_value = interrupts[0]
                   break

        if interrupt_value is None:
            if last_state is None:
                print("[Workflow] No final state was produced.")
                return None
            return last_state

        review_payload = interrupt_value.value
        print("\n[Workflow] Reviewer Agent has paused execution for human feedback.")
        print(json.dumps(review_payload, indent=2))

        if auto_approve:
            resume_value = "y"
            print("[Workflow] Auto-approval is enabled; resuming with approval.")
        else:
            resume_value = input("Enter reviewer response (y/n or revision guidance): ").strip()

        current_input = Command(resume=resume_value)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a LangGraph-based multi-agent orchestration workflow."
    )
    parser.add_argument(
        "--task",
        "-t",
        default="Scaffold a LangGraph orchestrator architecture.",
        help="Human task description for the orchestration workflow.",
    )
    parser.add_argument(
        "--repo",
        "-r",
        default=os.getcwd(),
        help="Path to the existing codebase to analyze.",
    )
    parser.add_argument(
        "--auto-approve",
        action="store_true",
        help="Automatically approve the reviewer step without prompting for input.",
    )
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Path to an optional .env file with provider and API key settings.",
    )
    parser.add_argument(
        "--provider",
        help="Optional LangGraph provider name to set in LANGGRAPH_PROVIDER.",
    )
    parser.add_argument(
        "--model",
        help="Optional LangGraph model name to set in LANGGRAPH_MODEL.",
    )
    parser.add_argument(
        "--openai-key",
        help="Optional OpenAI API key to set in OPENAI_API_KEY.",
    )
    parser.add_argument(
        "--anthropic-key",
        help="Optional Anthropic API key to set in ANTHROPIC_API_KEY.",
    )
    args = parser.parse_args()

    final_state = run_workflow(
        args.task,
        args.repo,
        args.auto_approve,
        env_file=args.env_file,
        provider=args.provider,
        model=args.model,
        openai_key=args.openai_key,
        anthropic_key=args.anthropic_key,
    )
    if final_state is None:
        print("\n[Workflow Complete] The workflow did not finish cleanly.")
        return

    print("\n[Workflow Complete] Final state summary:")
    for key in ["task_complete", "review_approved", "debug_errors", "human_feedback"]:
        print(f"  {key}: {final_state.get(key)}")


if __name__ == "__main__":
    main()
