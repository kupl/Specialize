from __future__ import annotations

"""Compatibility import for semantic LOAD_SUPER_ATTR construction evidence.

The implementation lives in :mod:`load_super_attr_component_construction`.
Keeping this module thin prevents the historical fixed-function and complete-
fragment provider from remaining as an accidental fallback.
"""

from .load_super_attr_component_construction import (
    LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION,
    SUPER_ATTR_SEMANTIC_PROFILES,
    CompilerEvidence,
    FastStepEvidence,
    GenericStepEvidence,
    InstallationPath,
    LoadSuperAttrConstructionReport,
    SuperAttrSemanticProfile,
    SuperProtocolEvidence,
    build_load_super_attr_construction_report,
)

__all__ = (
    "LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION",
    "SUPER_ATTR_SEMANTIC_PROFILES",
    "CompilerEvidence",
    "FastStepEvidence",
    "GenericStepEvidence",
    "InstallationPath",
    "LoadSuperAttrConstructionReport",
    "SuperAttrSemanticProfile",
    "SuperProtocolEvidence",
    "build_load_super_attr_construction_report",
)
