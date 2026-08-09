from __future__ import annotations

from langgraph.runtime import Runtime
from typing_extensions import TypedDict

from ..shared import OrchestratorContext, OrchestratorState


def orchestrator_agent(state: OrchestratorState, runtime: Runtime[OrchestratorContext]) -> OrchestratorState:
    if state.get("task_complete"):
        print("[Orchestrator] Task already marked complete. Routing to final gate.")
        return {"next_step": "final_gate"}

    if not state.get("plan"):
        print("[Orchestrator] No plan exists yet. Routing to Context Agent.")
        return {"task_complete": False, "next_step": "context_agent"}

    if state.get("debug_errors"):
        print("[Orchestrator] Debug Agent detected issues; sending the task back to the Code Agent.")
        return {"next_step": "code_agent"}

    if state.get("review_approved") is False:
        print("[Orchestrator] Review not approved. Routing back to Context Agent.")
        return {"next_step": "context_agent"}

    if state.get("review_approved") and not state.get("debug_errors"):
        print("[Orchestrator] Review approved and debug succeeded. Finalizing workflow.")
        return {"task_complete": True, "next_step": "final_gate"}

    print("[Orchestrator] Missing state information; routing to Context Agent.")
    return {"next_step": "context_agent"}


def final_gate(state: OrchestratorState, runtime: Runtime[OrchestratorContext]) -> OrchestratorState:
    print("[Final Gate] Workflow has completed.")
    if state.get("task_complete"):
        print("[Final Gate] Task is complete. Generated artifacts are available in './generated/'.")
    else:
        print("[Final Gate] Task did not complete successfully.")
    return state
