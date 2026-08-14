from __future__ import annotations

"""Compatibility import for semantic LOAD_GLOBAL construction evidence."""

from .load_global_component_construction import (
    LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION,
    LOAD_GLOBAL_SEMANTIC_PROFILES,
    CacheBinding,
    CacheWrite,
    GenericLoadEvidence,
    InstallationPath,
    LoadGlobalActionComponentEvidence,
    LoadGlobalConstructionReport,
    LoadGlobalSemanticProfile,
    build_load_global_construction_report,
)

__all__ = (
    "LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION",
    "LOAD_GLOBAL_SEMANTIC_PROFILES",
    "CacheBinding",
    "CacheWrite",
    "GenericLoadEvidence",
    "InstallationPath",
    "LoadGlobalActionComponentEvidence",
    "LoadGlobalConstructionReport",
    "LoadGlobalSemanticProfile",
    "build_load_global_construction_report",
)
