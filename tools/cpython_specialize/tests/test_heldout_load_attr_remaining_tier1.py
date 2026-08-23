from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutLoadAttrRemainingTier1Tests(unittest.TestCase):
    """Cover the five source-isolated LOAD_ATTR drifts left by the tier-1 audit."""

    def test_remaining_variants_prove_and_protocol_mutations_fail_closed(
        self,
    ) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-source"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.cache_construction import (
                CacheConstructionError,
                build_cache_construction_report,
                callable_construction_source_protocol,
            )
            from tools.cpython_specialize.cache_rocq_codegen import (
                generate_cache_construction_rocq,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.load_class_construction import (
                build_load_class_construction_report,
                load_class_source_protocol,
            )
            from tools.cpython_specialize.version_invalidation import (
                build_version_invalidation_report,
            )
            from tools.cpython_specialize.versioned_property import (
                build_versioned_property_report,
                versioned_property_source_protocol,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                instantiate_rocq,
                load_attr_callable_construction_evidence,
                load_attr_class_construction_evidence,
                load_attr_construction_evidence,
                match_rule,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            def must_reject(action, label):
                try:
                    action()
                except (CacheConstructionError, ValueError):
                    return
                raise AssertionError(f"{label} mutation was accepted")

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            invalidation = build_version_invalidation_report(root)

            slot_report = build_versioned_property_report(
                root, construction_groups=("object-slot",)
            )
            module_report = build_versioned_property_report(
                root, construction_groups=("module-dict",)
            )
            property_report = build_cache_construction_report(
                root, descriptor_cases=("PROPERTY",)
            )
            getattribute_report = build_cache_construction_report(
                root,
                descriptor_cases=("GETATTRIBUTE_IS_PYTHON_FUNCTION",),
            )
            class_report = build_load_class_construction_report(
                root, metaclass_checks=(True,)
            )

            slot_rule = extract_from_session(session, "LOAD_ATTR_SLOT")
            module_rule = extract_from_session(session, "LOAD_ATTR_MODULE")
            property_rule = extract_from_session(session, "LOAD_ATTR_PROPERTY")
            getattribute_rule = extract_from_session(
                session, "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN"
            )
            class_rule = extract_from_session(
                session, "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK"
            )

            cases = (
                (
                    slot_rule,
                    load_attr_construction_evidence(
                        slot_rule, slot_report, invalidation
                    ),
                    "load-attr.versioned-direct-cache-tier1-owner-close.v1",
                ),
                (
                    module_rule,
                    load_attr_construction_evidence(
                        module_rule, module_report, invalidation
                    ),
                    "load-attr.versioned-direct-cache-tier1-owner-close.v1",
                ),
                (
                    property_rule,
                    load_attr_callable_construction_evidence(
                        property_rule, property_report, invalidation
                    ),
                    "load-attr.callable-frame-entry-tier1.v1",
                ),
                (
                    getattribute_rule,
                    load_attr_callable_construction_evidence(
                        getattribute_rule, getattribute_report, invalidation
                    ),
                    "load-attr.callable-frame-entry-tier1.v1",
                ),
                (
                    class_rule,
                    load_attr_class_construction_evidence(
                        class_rule, class_report, invalidation
                    ),
                    "load-attr.class-descriptor-cache-tier1-class-first.v1",
                ),
            )

            results = {}
            for index, (rule, evidence, template_id) in enumerate(cases):
                matched = match_rule(rule, construction_evidence=evidence)
                assert matched.status is MatchStatus.UNIQUE, matched
                assert matched.selected_template == template_id, matched
                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                assert provisional.template_id == template_id
                assert provisional.proof_status is ProofStatus.OPEN
                assert provisional.trust_status is TrustStatus.CONTRACTS_USED
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                validated = mark_positive_binding_validated(
                    provisional, generated
                )
                assert validated.positive_binding_validation_status == "passed"

                renamed = replace(
                    rule,
                    name=f"ALPHA_REMAINING_LOAD_ATTR_{index}",
                    opcode=65300 + index,
                )
                renamed_match = match_rule(
                    renamed, construction_evidence=evidence
                )
                assert renamed_match.status is MatchStatus.UNIQUE, renamed_match
                assert renamed_match.selected_template == template_id

                wrong_protocol = replace(
                    evidence,
                    execution_protocol=evidence.execution_protocol + "+changed",
                )
                assert match_rule(
                    rule, construction_evidence=wrong_protocol
                ).status is MatchStatus.UNSUPPORTED

                changed_action = replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        outputs=rule.fast_action.outputs + ("unexpected",),
                    ),
                )
                assert match_rule(
                    changed_action, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

                missing_contract = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                open_plan = build_proof_plan(
                    missing_contract, construction_evidence=evidence
                )
                assert open_plan.proof_status is ProofStatus.OPEN
                assert open_plan.trust_status is TrustStatus.CONTRACT_REQUIRED
                results[rule.name] = template_id

            property_evidence = cases[2][1]
            assert property_evidence.variant_id == "property-live-code-shape-tier1"
            assert "function-version" not in (
                property_evidence.producer_consumer_protocol
            )
            property_plan = build_proof_plan(
                property_rule,
                construction_evidence=property_evidence,
                source_root=root,
            )
            property_contract_ids = {
                contract.contract_id for contract in property_plan.contracts
            }
            assert (
                "cpython.load-attr.callable.property.live-code-shape.v1"
                in property_contract_ids
            )
            assert not any(
                contract_id.endswith("property.function-version.v1")
                for contract_id in property_contract_ids
            )

            combined = build_cache_construction_report(root)
            combined_rocq = generate_cache_construction_rocq(combined)
            assert "property_source_installed_cache_sound" in combined_rocq
            assert "getattribute_source_installed_cache_sound" in combined_rocq
            assert "Theorem source_installed_cache_sound" not in combined_rocq

            slot = slot_report.constructions[0]
            assert versioned_property_source_protocol(slot) == (
                "object-slot-audit-only"
            )
            broken_slot = replace(
                slot,
                failure_checks=tuple(
                    check
                    for check in slot.failure_checks
                    if "Py_AUDIT_READ" not in check.condition
                ),
            )
            must_reject(
                lambda: versioned_property_source_protocol(broken_slot),
                "slot audit",
            )

            module = module_report.constructions[0]
            assert versioned_property_source_protocol(module) == (
                "module-getattr-absence"
            )
            broken_module = replace(
                module,
                source_bindings=tuple(
                    binding
                    for binding in module.source_bindings
                    if "__getattr__" not in binding.expression
                ),
            )
            must_reject(
                lambda: versioned_property_source_protocol(broken_module),
                "module getattr lookup",
            )

            property = property_report.constructions[0]
            assert callable_construction_source_protocol(property) == (
                "property-live-code-shape-tier1"
            )
            broken_property = replace(
                property,
                execution_guards=tuple(
                    guard
                    for guard in property.execution_guards
                    if "co_flags" not in guard
                ),
            )
            must_reject(
                lambda: callable_construction_source_protocol(broken_property),
                "property code flags",
            )

            getattribute = getattribute_report.constructions[0]
            assert callable_construction_source_protocol(getattribute) == (
                "getattribute-function-version-monolithic-tier1"
            )
            broken_getattribute = replace(
                getattribute, fast_contract="trusted:changed"
            )
            must_reject(
                lambda: callable_construction_source_protocol(
                    broken_getattribute
                ),
                "getattribute action contract",
            )

            class_item = class_report.constructions[0]
            assert load_class_source_protocol(class_item) == (
                "class@type-version+metaclass@keys-version"
            )
            first_binding = replace(
                class_item.cache_bindings[0], written_value="changed"
            )
            broken_class = replace(
                class_item,
                cache_bindings=(
                    first_binding,
                    *class_item.cache_bindings[1:],
                ),
            )
            must_reject(
                lambda: load_class_source_protocol(broken_class),
                "class cache producer",
            )

            print(json.dumps(results, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out remaining LOAD_ATTR subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result),
            {
                "LOAD_ATTR_SLOT",
                "LOAD_ATTR_MODULE",
                "LOAD_ATTR_PROPERTY",
                "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
                "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
            },
        )


if __name__ == "__main__":
    unittest.main()
