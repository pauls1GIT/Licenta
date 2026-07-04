"""Module loader — reads learning plan JSON files, builds ModuleDefinition objects,
and validates the DAG (cycle detection + missing prerequisite IDs) at import time.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from app.domain.domain_entities import CriterionDefinition, ModuleDefinition
from app.domain.domain_errors import AppError

_MODULES_DIR = Path(__file__).parent / "modules"


def _parse_module(data: dict, path: Path) -> ModuleDefinition:
    try:
        criteria = [
            CriterionDefinition(
                id=str(c["id"]),
                description=str(c["description"]),
                weight=float(c.get("weight", 1.0)),
                min_correct_exercises=int(c.get("min_correct_exercises", 1)),
            )
            for c in data["criteria"]
        ]
        return ModuleDefinition(
            id=str(data["id"]),
            schema_version=int(data["schema_version"]),
            level=str(data["level"]),
            title=str(data["title"]),
            subject=str(data["subject"]),
            prerequisites=[str(p) for p in data.get("prerequisites", [])],
            llm_context=str(data["llm_context"]),
            revision_prompt=str(data["revision_prompt"]),
            criteria=criteria,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise AppError(
            "INVALID_MODULE_DEFINITION",
            f"Module file '{path.name}' is malformed: {exc}",
            500,
        ) from exc


def _validate_dag(modules: Dict[str, ModuleDefinition]) -> None:
    """Raise AppError if any prerequisite ID is missing or if there is a cycle."""
    # 1. Missing IDs
    for mod in modules.values():
        for prereq in mod.prerequisites:
            if prereq not in modules:
                raise AppError(
                    "DAG_MISSING_NODE",
                    f"Module '{mod.id}' lists unknown prerequisite '{prereq}'",
                    500,
                )

    # 2. Cycle detection via DFS (white=0, grey=1, black=2)
    color: dict[str, int] = {mid: 0 for mid in modules}

    def dfs(node: str) -> None:
        color[node] = 1
        for prereq in modules[node].prerequisites:
            if color[prereq] == 1:
                raise AppError(
                    "DAG_CYCLE_DETECTED",
                    f"Cycle detected in learning plan graph involving module '{node}'",
                    500,
                )
            if color[prereq] == 0:
                dfs(prereq)
        color[node] = 2

    for mid in modules:
        if color[mid] == 0:
            dfs(mid)


def load_all_modules(directory: Path = _MODULES_DIR) -> Dict[str, ModuleDefinition]:
    modules: Dict[str, ModuleDefinition] = {}
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        mod = _parse_module(data, path)
        if mod.id in modules:
            raise AppError(
                "DUPLICATE_MODULE_ID",
                f"Duplicate module id '{mod.id}' in file '{path.name}'",
                500,
            )
        modules[mod.id] = mod
    _validate_dag(modules)
    return modules


# Singleton registry — validated once at import time.
MODULE_REGISTRY: Dict[str, ModuleDefinition] = load_all_modules()


