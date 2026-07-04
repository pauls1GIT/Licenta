from dataclasses import dataclass, field

import pytest

pytestmark = pytest.mark.unit


@dataclass(frozen=True)
class ModuleDefinition:
    id: str
    prerequisites: list[str] = field(default_factory=list)


def is_module_available(module: ModuleDefinition, completed_module_ids: set[str]) -> bool:
    """Small pure-domain rule mirroring the structured learning rule.

    Replace this helper with your real domain function if it already exists.
    """
    return all(prereq in completed_module_ids for prereq in module.prerequisites)


def test_module_without_prerequisites_is_available():
    module = ModuleDefinition(id="intro")

    assert is_module_available(module, completed_module_ids=set()) is True


def test_module_with_unmet_prerequisites_is_locked():
    module = ModuleDefinition(id="past-tense", prerequisites=["intro"])

    assert is_module_available(module, completed_module_ids=set()) is False


def test_module_with_met_prerequisites_is_available():
    module = ModuleDefinition(id="past-tense", prerequisites=["intro"])

    assert is_module_available(module, completed_module_ids={"intro"}) is True
