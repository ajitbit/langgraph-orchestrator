from __future__ import annotations

from langgraph.runtime import Runtime
from langgraph.types import interrupt

from ..shared import OrchestratorContext, OrchestratorState


def reviewer_agent(state: OrchestratorState, runtime: Runtime[OrchestratorContext]) -> OrchestratorState:
    print("[Reviewer Agent] Pausing workflow for human review.")
    plan = state.get("plan", [])
    if plan:
        print("[Reviewer Agent] Proposed plan:")
        for idx, step in enumerate(plan, start=1):
            print(f"  {idx}. {step}")

    generated_files = list(state.get("generated_files", {}).keys())
    if generated_files:
        print("[Reviewer Agent] Generated files for review:")
        for path in generated_files:
            print(f"  - {path}")
    else:
        print("[Reviewer Agent] No generated files exist yet.")

    if state.get("auto_approve"):
        print("[Reviewer Agent] Auto-approval mode enabled. Approving without user interaction.")
        return {"review_approved": True, "human_feedback": "Auto-approved.", "next_step": "code_agent"}

    payload = {
        "review_plan": plan,
        "generated_files": generated_files,
        "instructions": (
            "Please review the proposed plan and generated files, then respond with 'y' to approve "
            "or any other value to request revisions."
        ),
    }

    review_response = interrupt(payload)
    approval = str(review_response).strip().lower()
    if approval in ("y", "yes"):
        print("[Reviewer Agent] Human reviewer approved the workflow.")
        return {"review_approved": True, "human_feedback": "Approved.", "next_step": "code_agent"}

    print("[Reviewer Agent] Human reviewer requested revisions.")
    return {
        "review_approved": False,
        "human_feedback": str(review_response) if review_response is not None else "Revision requested.",
        "next_step": "context_agent",
    }
