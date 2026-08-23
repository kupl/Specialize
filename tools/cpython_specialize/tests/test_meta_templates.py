from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.cpython_specialize.templates.meta_templates import (
    META_EXTRACTION_ADAPTERS,
    build_meta_template_report,
    validate_meta_template_report,
)


ROOT = Path(__file__).resolve().parents[3]
GENERATED = ROOT / "tools/cpython_specialize/generated"


def test_meta_template_report_recomputes_and_has_four_kernel_bodies() -> None:
    inventory = json.loads((GENERATED / "CPython315TemplateInventory.json").read_text())
    recorded = json.loads((GENERATED / "CPython315MetaTemplates.json").read_text())
    validate_meta_template_report(recorded, inventory=inventory, project_root=ROOT)
    rebuilt = build_meta_template_report(inventory, project_root=ROOT)
    assert rebuilt == recorded
    assert recorded["metrics"]["unique_shared_proof_body_count"] == len(META_EXTRACTION_ADAPTERS) == 4


def test_legacy_meta_templates_have_no_production_consumers() -> None:
    report = json.loads((GENERATED / "CPython315MetaTemplates.json").read_text())
    assert report["production_status"] == "superseded-by-effect-ir-goal-synthesis"
    assert report["metrics"]["direct_shared_body_consumer_count"] == 0
    for meta in report["meta_templates"]:
        for instance in meta["instances"]:
            for consumer in instance["proof_consumption"]:
                assert consumer["status"] != "direct"


class MetaTemplateTests(unittest.TestCase):
    test_meta_template_report_recomputes_and_has_four_kernel_bodies = staticmethod(
        test_meta_template_report_recomputes_and_has_four_kernel_bodies
    )
    test_legacy_meta_templates_have_no_production_consumers = staticmethod(
        test_legacy_meta_templates_have_no_production_consumers
    )
