from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Dict

from langgraph.runtime import Runtime

from ..shared import OrchestratorContext, OrchestratorState


def code_agent(state: OrchestratorState, runtime: Runtime[OrchestratorContext]) -> OrchestratorState:
    print("[Code Agent] Creating generated code artifacts for the current plan.")
    output_dir = Path("generated")
    output_dir.mkdir(parents=True, exist_ok=True)

    generated_files: Dict[str, str] = {}

    orchestrator_workflow = textwrap.dedent(
        '''
        """Generated orchestrator workflow stub."""

        from generated.agents.orchestrator import orchestrator_main


        def main() -> None:
            print("Running the generated orchestrator workflow.")
            orchestrator_main()


        if __name__ == "__main__":
            main()
        ''',
    ).strip()

    agent_init = textwrap.dedent(
        '''
        """Generated LangGraph agent package."""

        from .orchestrator import orchestrator_main
        from .context import context_main
        from .reviewer import reviewer_main
        from .code import code_main
        from .debug import debug_main

        __all__ = [
            "orchestrator_main",
            "context_main",
            "reviewer_main",
            "code_main",
            "debug_main",
        ]
        ''',
    ).strip()

    orchestrator_agent_stub = textwrap.dedent(
        '''
        """Generated orchestrator agent stub."""

        def orchestrator_main() -> None:
            print("[generated] Orchestrator stub invoked.")
        ''',
    ).strip()

    context_agent_stub = textwrap.dedent(
        '''
        """Generated context agent stub."""

        def context_main() -> None:
            print("[generated] Context stub invoked.")
        ''',
    ).strip()

    reviewer_agent_stub = textwrap.dedent(
        '''
        """Generated reviewer agent stub."""

        def reviewer_main() -> None:
            print("[generated] Reviewer stub invoked.")
        ''',
    ).strip()

    code_agent_stub = textwrap.dedent(
        '''
        """Generated code agent stub."""

        def code_main() -> None:
            print("[generated] Code stub invoked.")
        ''',
    ).strip()

    debug_agent_stub = textwrap.dedent(
        '''
        """Generated debug agent stub."""

        def debug_main() -> None:
            print("[generated] Debug stub invoked.")
        ''',
    ).strip()

    readme_text = textwrap.dedent(
        '''
        # Generated LangGraph Multi-Agent Workflow

        This generated project contains a skeleton LangGraph orchestrator workflow.

        Generated files:
        - `orchestrator_workflow.py`
        - `agents/__init__.py`
        - `agents/orchestrator.py`
        - `agents/context.py`
        - `agents/reviewer.py`
        - `agents/code.py`
        - `agents/debug.py`
        ''',
    ).strip()

    files_to_write = {
        "generated/orchestrator_workflow.py": orchestrator_workflow,
        "generated/agents/__init__.py": agent_init,
        "generated/agents/orchestrator.py": orchestrator_agent_stub,
        "generated/agents/context.py": context_agent_stub,
        "generated/agents/reviewer.py": reviewer_agent_stub,
        "generated/agents/code.py": code_agent_stub,
        "generated/agents/debug.py": debug_agent_stub,
        "generated/README.md": readme_text,
    }

    for path, content in files_to_write.items():
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        generated_files[str(destination)] = content
        print(f"[Code Agent] Wrote {destination}")

    return {
        "generated_files": generated_files,
        "debug_errors": [],
        "next_step": "debug_agent",
    }
