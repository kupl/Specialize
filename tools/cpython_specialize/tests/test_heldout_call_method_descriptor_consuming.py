from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingMethodDescriptorCallTests(unittest.TestCase):
    """Exercise 3.14's four consuming method-descriptor CALL protocols."""

    def test_consuming_descriptor_calls_prove_and_mutations_fail_closed(
        self,
    ) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-3.14-8ece4da"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.call_capability_construction import (
                build_method_descriptor_call_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                call_method_descriptor_construction_evidence,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.capabilities import (
                CALL_METHOD_DESCRIPTOR_CAPABILITY,
                call_capability,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_method_descriptor_call_construction_report(root)
            assert report.schema_version == 2
            assert report.remaining_trusted_contracts == (
                "periodic-check-preserves-method-descriptor-call-outcome",
                "same-native-method-descriptor-call-payload",
                "generic-method-descriptor-validation-observation",
                "generic-recursion-entry-and-restore-observation",
                "generic-function-result-validation-observation",
            )

            expected = {
                "CALL_METHOD_DESCRIPTOR_FAST": (
                    "descriptor-fastcall-consuming",
                    "MethodDescriptorFast",
                    "_PyCFunctionFast_CAST",
                    3,
                ),
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
                    "descriptor-fastcall-keywords-consuming",
                    "MethodDescriptorFastWithKeywords",
                    "_PyCFunctionFastWithKeywords_CAST",
                    3,
                ),
                "CALL_METHOD_DESCRIPTOR_NOARGS": (
                    "descriptor-noargs-consuming",
                    "MethodDescriptorNoArgs",
                    "_PyCFunction_TrampolineCall",
                    2,
                ),
                "CALL_METHOD_DESCRIPTOR_O": (
                    "descriptor-one-arg-consuming",
                    "MethodDescriptorO",
                    "_PyCFunction_TrampolineCall",
                    2,
                ),
            }
            results = {}
            for name, (variant, kind, helper, effect_count) in expected.items():
                rule = extract_from_session(session, name)
                assert call_capability(rule) == CALL_METHOD_DESCRIPTOR_CAPABILITY
                evidence = call_method_descriptor_construction_evidence(
                    rule, report
                )
                assert evidence.variant_id == variant
                assert "consuming-cleanup" in evidence.execution_protocol
                observable = evidence.native_call_observable_ir
                assert observable is not None
                assert observable.variant_id == variant
                assert len(observable.generic_path_predicates) == 2
                assert all(
                    direction == "false"
                    for _condition, direction
                    in observable.generic_path_predicates
                )
                assert observable.generic_only_observable_effects == (
                    "generic-method-descriptor-validation-observation",
                    "generic-recursion-entry-and-restore-observation",
                    "generic-function-result-validation-observation",
                )

                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == (
                    "call.exact-method-descriptor.v1"
                )
                assert dict(match.bindings)["call_method_descriptor_kind"] == kind
                assert len(rule.runtime_effects) == effect_count

                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                assert provisional.trust_status is TrustStatus.CONTRACTS_USED
                actual_boundaries = {
                    item.semantic_boundary for item in provisional.contracts
                }
                expected_boundaries = {
                    "source-assembled-specialized-transition",
                    "source-effect-frontier-1",
                    "source-effect-frontier-2",
                    "source-effect-frontier-3",
                    "source-effect-frontier-4",
                    "source-effect-frontier-5",
                }
                assert actual_boundaries == expected_boundaries, (
                    sorted(actual_boundaries), sorted(expected_boundaries)
                )
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                    generic_path_ir=provisional.generic_path_ir,
                )
                validated = mark_positive_binding_validated(
                    provisional, generated
                )
                assert artifact_for_plan(validated) is not None

                old_uop = rule.fast_action.uop
                new_uop = f"_ALPHA_{kind.upper()}"
                renamed = replace(
                    rule,
                    name=f"ALPHA_{name}",
                    opcode=65517,
                    parts=tuple(
                        replace(part, name=new_uop)
                        if getattr(part, "name", None) == old_uop
                        else part
                        for part in rule.parts
                    ),
                    guards=tuple(
                        replace(guard, uop=new_uop)
                        if guard.uop == old_uop
                        else guard
                        for guard in rule.guards
                    ),
                    exits=tuple(
                        replace(item, uop=new_uop)
                        if item.uop == old_uop
                        else item
                        for item in rule.exits
                    ),
                    runtime_effects=tuple(
                        replace(item, uop=new_uop)
                        if item.uop == old_uop
                        else item
                        for item in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=new_uop,
                        trusted_contract=f"trusted:uop:{new_uop}",
                    ),
                )
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE
                instantiate_rocq(
                    renamed,
                    construction_evidence=evidence,
                    generic_path_ir=provisional.generic_path_ir,
                )

                mutations = (
                    replace(
                        rule,
                        guards=(
                            replace(
                                rule.guards[0],
                                condition="total_args != 999",
                            ),
                            *rule.guards[1:],
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            body=rule.fast_action.body.replace(
                                helper, "MUTATED_DESCRIPTOR_HELPER", 1
                            ),
                        ),
                    ),
                    replace(
                        rule,
                        runtime_effects=(
                            replace(
                                rule.runtime_effects[0],
                                primitive="ERROR_NO_POP",
                            ),
                            *rule.runtime_effects[1:],
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            outputs=("res", "retained_callable"),
                        ),
                    ),
                    replace(
                        rule,
                        parts=(
                            replace(rule.parts[0], size=7),
                            *rule.parts[1:],
                        ),
                    ),
                )
                for mutation_index, changed in enumerate(mutations):
                    changed_match = match_rule(
                        changed, construction_evidence=evidence
                    )
                    assert changed_match.status is MatchStatus.UNSUPPORTED, (
                        mutation_index, changed_match
                    )

                wrong_evidence = replace(
                    evidence,
                    execution_protocol="mutated-consuming-protocol",
                )
                assert match_rule(
                    rule, construction_evidence=wrong_evidence
                ).status is MatchStatus.UNSUPPORTED

                missing_contract = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                assert match_rule(
                    missing_contract, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE
                open_plan = build_proof_plan(
                    missing_contract, construction_evidence=evidence
                )
                assert open_plan.proof_status is ProofStatus.OPEN
                assert open_plan.trust_status is TrustStatus.CONTRACT_REQUIRED
                results[name] = {
                    "variant": variant,
                    "fingerprint": normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                }

            changed_report = replace(
                report,
                rules=tuple(
                    replace(
                        item,
                        fast_outputs=("callable", "self_or_null", "args"),
                    )
                    if item.target == "CALL_METHOD_DESCRIPTOR_FAST"
                    else item
                    for item in report.rules
                ),
            )
            rule = extract_from_session(session, "CALL_METHOD_DESCRIPTOR_FAST")
            try:
                call_method_descriptor_construction_evidence(
                    rule, changed_report
                )
            except ValueError as error:
                assert "semantic component changed" in str(error)
            else:
                raise AssertionError("mutated execution report accepted")

            print(json.dumps(results, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=240,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out consuming method-descriptor subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result),
            {
                "CALL_METHOD_DESCRIPTOR_FAST",
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "CALL_METHOD_DESCRIPTOR_NOARGS",
                "CALL_METHOD_DESCRIPTOR_O",
            },
        )
        self.assertEqual(
            len({item["fingerprint"] for item in result.values()}),
            4,
        )


if __name__ == "__main__":
    unittest.main()
