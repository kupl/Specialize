from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.cpython_specialize.templates.template_minimality import (
    build_template_minimality_report,
    validate_template_minimality_report,
)


ROOT = Path(__file__).resolve().parents[3]
GENERATED = ROOT / "tools/cpython_specialize/generated"


def _inputs() -> tuple[dict, dict, dict]:
    return tuple(
        json.loads((GENERATED / name).read_text())
        for name in (
            "CPython315TemplateInventory.json",
            "CPython315TemplateGenerality.json",
            "CPython315MetaTemplates.json",
        )
    )


def test_every_singleton_has_an_independent_semantic_reason() -> None:
    inventory, generality, meta = _inputs()
    report = json.loads((GENERATED / "CPython315TemplateMinimality.json").read_text())
    kwargs = {
        "inventory": inventory,
        "inventory_path": GENERATED / "CPython315TemplateInventory.json",
        "generality": generality,
        "generality_path": GENERATED / "CPython315TemplateGenerality.json",
        "meta_templates": meta,
        "meta_path": GENERATED / "CPython315MetaTemplates.json",
        "project_root": ROOT,
    }
    validate_template_minimality_report(report, **kwargs)
    assert build_template_minimality_report(**kwargs) == report
    assert report["metrics"]["singleton_template_count"] == report["metrics"][
        "singleton_reason_count"
    ]
    assert report["metrics"]["identity_only_merge_candidate_count"] == 0
    assert report["production_status"] == (
        "superseded-by-three-production-typed-effect-grammar"
    )
    assert report["metrics"]["typed_effect_production_count"] == 3
    assert report["metrics"]["renderer_terminal_count"] == 49
    assert report["metrics"]["renderer_terminal_counts_by_production"] == {
        "direct": 11,
        "helper-contract": 2,
        "structural": 36,
    }


def test_contract_identity_and_skipped_experiment_are_explicit() -> None:
    report = json.loads(
        (GENERATED / "CPython315TemplateMinimality.json").read_text()
    )
    assert report["contract_identity_split"]["status"] == "implemented"
    assert report["held_out_merge_comparison"]["status"].startswith("skipped-by-user")
    assert report["held_out_merge_comparison"]["false_acceptance"] is None


class TemplateMinimalityTests(unittest.TestCase):
    test_every_singleton_has_an_independent_semantic_reason = staticmethod(
        test_every_singleton_has_an_independent_semantic_reason
    )
    test_contract_identity_and_skipped_experiment_are_explicit = staticmethod(
        test_contract_identity_and_skipped_experiment_are_explicit
    )
