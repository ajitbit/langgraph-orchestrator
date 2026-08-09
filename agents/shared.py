from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List
from typing_extensions import TypedDict


class OrchestratorState(TypedDict, total=False):
    task_description: str
    codebase_path: str
    plan: List[str]
    generated_files: Dict[str, str]
    debug_errors: List[str]
    review_approved: bool
    task_complete: bool
    next_step: str
    human_feedback: str
    auto_approve: bool


class OrchestratorContext(TypedDict, total=False):
    repo_path: str


def inspect_codebase(codebase_path: str | None) -> str:
    if not codebase_path:
        return "No codebase path provided."

    root = Path(codebase_path)
    if not root.exists() or not root.is_dir():
        return f"Codebase path '{codebase_path}' does not exist or is not a directory."

    entries: List[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        if dirpath.endswith("__pycache__"):
            continue
        rel_dir = Path(dirpath).relative_to(root)
        for filename in sorted(filenames):
            if filename.startswith("."):
                continue
            if len(entries) >= 50:
                break
            rel_file = rel_dir / filename if rel_dir != Path(".") else Path(filename)
            entries.append(str(rel_file))
        if len(entries) >= 50:
            break

    if not entries:
        return "Codebase directory is empty or contains only ignored files."

    summary = "\n".join(entries)
    return f"Found {len(entries)} files:\n{summary}"
