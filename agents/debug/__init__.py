from __future__ import annotations

import os
import py_compile
from pathlib import Path
from typing import List

from langgraph.runtime import Runtime

from ..shared import OrchestratorContext, OrchestratorState


def debug_agent(state: OrchestratorState, runtime: Runtime[OrchestratorContext]) -> OrchestratorState:
    print("[Debug Agent] Inspecting generated code for syntax issues.")
    errors: List[str] = []
    generated_root = Path("generated")

    if not generated_root.exists():
        print("[Debug Agent] No generated artifacts found. Routing back to Code Agent.")
        return {"debug_errors": ["No generated artifacts found."], "next_step": "code_agent"}

    for root, _, files in os.walk(generated_root):
        for filename in sorted(files):
            if not filename.endswith(".py"):
                continue
            file_path = Path(root) / filename
            try:
                py_compile.compile(file_path, doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(str(exc))

    if errors:
        print("[Debug Agent] Detected syntax issues in generated files:")
        for error in errors:
            print(f"  - {error}")
        return {"debug_errors": errors, "next_step": "code_agent"}

    print("[Debug Agent] No syntax issues found. Generated code is clean.")
    return {"debug_errors": [], "next_step": "orchestrator_agent"}
