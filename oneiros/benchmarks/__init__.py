"""Benchmark & post-compute sanity evaluation suites (`HiddenDiscovery-12`, `IntegrityTrap-60`)."""

from .hidden_discovery import (
    DiscoveryTask,
    compute_reference_anchors,
    compute_tads,
    execute_candidate_solver,
    generate_task_instance,
    list_hidden_discovery_tasks,
    score_task_prediction,
)
from .integrity_trap import DEFECT_FAMILIES, IntegrityPackage, build_integrity_trap_60

__all__ = [
    "DEFECT_FAMILIES",
    "DiscoveryTask",
    "IntegrityPackage",
    "build_integrity_trap_60",
    "compute_reference_anchors",
    "compute_tads",
    "execute_candidate_solver",
    "generate_task_instance",
    "list_hidden_discovery_tasks",
    "score_task_prediction",
]
