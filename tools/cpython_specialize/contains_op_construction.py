from __future__ import annotations

"""Compatibility import for semantic CONTAINS_OP construction evidence."""

from .contains_op_component_construction import (
    CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION,
    CONTAINS_SEMANTIC_PROFILES,
    ContainsActionComponentEvidence,
    ContainsOpConstructionReport,
    ContainsSemanticProfile,
    ContainsStepEvidence,
    InstallationPath,
    ProtocolComponentEvidence,
    ProtocolDispatchEvidence,
    build_contains_op_construction_report,
)

# Opcode spellings are extraction join keys, not provider selectors.
DICT_TARGET = "CONTAINS_OP_DICT"
SET_TARGET = "CONTAINS_OP_SET"

__all__ = (
    "CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION",
    "CONTAINS_SEMANTIC_PROFILES",
    "ContainsActionComponentEvidence",
    "ContainsOpConstructionReport",
    "ContainsSemanticProfile",
    "ContainsStepEvidence",
    "InstallationPath",
    "ProtocolComponentEvidence",
    "ProtocolDispatchEvidence",
    "build_contains_op_construction_report",
    "DICT_TARGET",
    "SET_TARGET",
)
