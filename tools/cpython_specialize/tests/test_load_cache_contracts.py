from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path


from tools.cpython_specialize.load_cache_mutators import (
    LoadCacheMutatorError,
    _write_coverage,
    extract_load_attr_mutation_catalog,
)
from tools.cpython_specialize.templates.manifest import sha256_file


ROOT = Path(__file__).resolve().parents[3]
CPYTHON_ROOT = Path("/home/wonseokoh/cpython-callkw-315b4")
REPORT = ROOT / "tools/cpython_specialize/generated/CPython315LoadAttrCacheContracts.json"


def test_minimal_cache_invariant_is_not_outcome_equivalence() -> None:
    report = json.loads(REPORT.read_text())
    assert report["metrics"]["load_attr_rule_count"] == 13
    assert report["metrics"]["minimal_invariant_component_count"] == 4
    assert report["metrics"]["trusted_generic_agreement_count"] == 13
    assert all(
        item["separate_action_contract"]["status"] == "trusted"
        for item in report["instances"]
    )
    assert "outcome agreement" in report["claim_boundary"]


def test_classification_and_mutator_coverage_are_derived() -> None:
    report = json.loads(REPORT.read_text())
    assert report["descriptor_classification_transition"][
        "captured_classification_consumed"
    ] is True
    assert report["metrics"]["captured_classification_consumed_count"] == 12
    invalidation = report["invalidation_transitions"]
    assert invalidation["type_mutation"]["status"] == "derived"
    assert invalidation["subclass_mutation"]["status"] == "derived"
    assert invalidation["shared_keys_owner_mutation"]["status"] == "derived"
    assert invalidation["shared_keys_owner_mutation"][
        "type_version_invalidation_required"
    ] is False
    coverage = invalidation["relevant_mutator_coverage"]
    assert coverage["status"] == "source-bound-certificate"
    assert coverage["exhaustive"] is True
    assert coverage["classified_function_count"] == 27
    assert coverage["classified_write_site_count"] == 34
    assert report["metrics"]["open_invalidation_obligation_count"] == 0
    assert report["metrics"]["caller_provided_layout_contract_count"] == 0


def test_cache_invariant_certificate_is_kernel_and_source_bound() -> None:
    report = json.loads(REPORT.read_text())
    certificate = report["certificate"]
    assert certificate["kernel_check_status"] == "passed"
    assert certificate["theorem_count"] == 24
    for path_key, hash_key in (
        ("source", "source_sha256"),
        ("kernel_artifact", "kernel_artifact_sha256"),
    ):
        path = ROOT / certificate[path_key]
        assert path.is_file()
        assert sha256_file(path) == certificate[hash_key]
    assert len(report["source_binding"]["protocol_models"]) == 2
    assert len(certificate["protocol_kernel_artifacts"]) == 3
    for binding in report["source_binding"]["protocol_models"]:
        assert sha256_file(ROOT / binding["path"]) == binding["sha256"]


def test_mutator_catalog_rejects_an_unclassified_observed_write() -> None:
    catalog = extract_load_attr_mutation_catalog(CPYTHON_ROOT)
    with tempfile.TemporaryDirectory() as directory:
        temporary_root = Path(directory)
        objects = temporary_root / "Objects"
        objects.mkdir()
        for filename in ("typeobject.c", "dictobject.c"):
            shutil.copy2(CPYTHON_ROOT / "Objects" / filename, objects / filename)
        with (objects / "dictobject.c").open("a") as stream:
            stream.write(
                "\nFT_ATOMIC_STORE_UINT32_RELAXED(fake->dk_version, 0);\n"
            )
        try:
            _write_coverage(temporary_root, catalog["functions"])
        except LoadCacheMutatorError as error:
            assert "unclassified" in str(error)
        else:
            raise AssertionError("unclassified write was accepted")


class LoadCacheContractTests(unittest.TestCase):
    test_minimal_cache_invariant_is_not_outcome_equivalence = staticmethod(
        test_minimal_cache_invariant_is_not_outcome_equivalence
    )
    test_classification_and_mutator_coverage_are_derived = staticmethod(
        test_classification_and_mutator_coverage_are_derived
    )
    test_cache_invariant_certificate_is_kernel_and_source_bound = staticmethod(
        test_cache_invariant_certificate_is_kernel_and_source_bound
    )
    test_mutator_catalog_rejects_an_unclassified_observed_write = staticmethod(
        test_mutator_catalog_rejects_an_unclassified_observed_write
    )
