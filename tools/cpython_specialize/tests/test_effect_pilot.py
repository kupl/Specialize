from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.cpython_specialize.effect_pilot import (
    FRAME_SCOPE,
    LOOKUP_SCOPE,
    audit_discovery_engine,
    validate_report,
)


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "tools/cpython_specialize/generated/effect_pilot"


def test_sealed_solver_contains_no_known_failure_identity() -> None:
    audit = audit_discovery_engine(ROOT)
    assert audit["forbidden_identity_matches"] == []


def test_effect_pilot_reports_are_content_addressed() -> None:
    names = (
        "CPython315EffectSummaries.json",
        "CPython315EffectSolverResults.json",
        "CPython315EffectProvenanceLedger.json",
        "CPython315EffectCertificates.json",
        "CPython315EffectRepairs.json",
    )
    assert all(validate_report(OUTPUT / name) == () for name in names)


def test_effect_pilot_has_full_declared_scope_and_concrete_mutation_witnesses() -> None:
    summaries = json.loads((OUTPUT / "CPython315EffectSummaries.json").read_text())
    solvers = json.loads((OUTPUT / "CPython315EffectSolverResults.json").read_text())
    certificates = json.loads((OUTPUT / "CPython315EffectCertificates.json").read_text())
    summary_labels = {item["label"] for item in summaries["summaries"]}
    assert summary_labels == set(FRAME_SCOPE + LOOKUP_SCOPE)
    assert solvers["metrics"]["guard_deletion_mutation_count"] == 39
    assert solvers["metrics"]["guard_deletion_witness_count"] == 39
    assert solvers["metrics"]["guard_deletion_witness_rate"] == 1.0
    for entry in solvers["results"]:
        result = entry["result"]
        if result["status"] == "sat":
            assert result["model"] is not None
            assert result["observations"]["generic"] != result["observations"]["specialized"]
    assert certificates["kernel_pass_count"] == 65


class EffectPilotTests(unittest.TestCase):
    test_sealed_solver_contains_no_known_failure_identity = staticmethod(
        test_sealed_solver_contains_no_known_failure_identity
    )
    test_effect_pilot_reports_are_content_addressed = staticmethod(
        test_effect_pilot_reports_are_content_addressed
    )
    test_effect_pilot_has_full_declared_scope_and_concrete_mutation_witnesses = (
        staticmethod(
            test_effect_pilot_has_full_declared_scope_and_concrete_mutation_witnesses
        )
    )
