from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingBuiltinCallTests(unittest.TestCase):
    """Exercise 3.14's consuming exact-PyCFunction FASTCALL protocol."""

    def test_consuming_builtin_calls_prove_and_mutations_fail_closed(self) -> None:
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
                build_builtin_fast_call_construction_report,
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
                call_builtin_construction_evidence,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.capabilities import (
                CALL_BUILTIN_FAST_CAPABILITY,
                call_capability,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_builtin_fast_call_construction_report(root)
            assert report.schema_version == 2
            assert report.remaining_trusted_contracts == (
                "periodic-check-preserves-call-outcome",
                "same-native-cfunction-call-payload",
                "generic-recursion-entry-and-restore-observation",
                "generic-function-result-validation-observation",
            )

            expected = {
                "CALL_BUILTIN_FAST": (
                    "builtin-fastcall-consuming",
                    "BuiltinFast",
                ),
                "CALL_BUILTIN_FAST_WITH_KEYWORDS": (
                    "builtin-fastcall-keywords-consuming",
                    "BuiltinFastWithKeywords",
                ),
                "CALL_BUILTIN_O": (
                    "builtin-o",
                    "BuiltinO",
                ),
            }
            results = {}
            for name, (variant, kind) in expected.items():
                rule = extract_from_session(session, name)
                assert call_capability(rule) == CALL_BUILTIN_FAST_CAPABILITY
                evidence = call_builtin_construction_evidence(rule, report)
                assert evidence.variant_id == variant
                if name == "CALL_BUILTIN_O":
                    assert "METH_O-trampoline" in evidence.execution_protocol
                else:
                    assert "consuming-cleanup" in evidence.execution_protocol
                assert evidence.builtin_call_observable_ir is not None
                assert evidence.builtin_call_observable_ir.fast_guard_effect_protocol == (
                    "guard-evaluation-prefix-before-native-action"
                )
                assert evidence.builtin_call_observable_ir.fast_guard_layout_kind == (
                    "inline-action-prefix"
                )

                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == (
                    "call.exact-cfunction-fastcall.v1"
                )
                assert dict(match.bindings)["call_builtin_kind"] == kind

                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                assert provisional.trust_status is TrustStatus.CONTRACTS_USED
                assert {
                    item.semantic_boundary for item in provisional.contracts
                } == {
                    "source-assembled-specialized-transition",
                    "source-effect-frontier-1",
                    "source-effect-frontier-2",
                    "source-effect-frontier-3",
                    "source-effect-frontier-4",
                }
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

                renamed = replace(rule, name=f"ALPHA_{name}", opcode=65518)
                assert normalize_rule(
                    renamed, construction_evidence=evidence
                ).fingerprint() == normalize_rule(
                    rule, construction_evidence=evidence
                ).fingerprint()
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE

                mutations = (
                    replace(
                        rule,
                        guards=(
                            rule.guards[0],
                            replace(
                                rule.guards[1],
                                condition=(
                                    "PyCFunction_GET_FLAGS ( callable_o ) "
                                    "!= METH_NOARGS"
                                ),
                            ),
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            body=rule.fast_action.body.replace(
                                "_PyCFunction_TrampolineCall"
                                if name == "CALL_BUILTIN_O"
                                else (
                                    "_PyCFunctionFastWithKeywords_CAST"
                                    if "WITH_KEYWORDS" in name
                                    else "_PyCFunctionFast_CAST"
                                ),
                                "MUTATED_FASTCALL_CAST",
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
                )
                for changed in mutations:
                    assert match_rule(
                        changed, construction_evidence=evidence
                    ).status is MatchStatus.UNSUPPORTED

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
                    if item.target == "CALL_BUILTIN_FAST"
                    else item
                    for item in report.rules
                ),
            )
            rule = extract_from_session(session, "CALL_BUILTIN_FAST")
            try:
                call_builtin_construction_evidence(rule, changed_report)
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
                "held-out consuming builtin-call subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(set(result), {
            "CALL_BUILTIN_FAST",
            "CALL_BUILTIN_FAST_WITH_KEYWORDS",
            "CALL_BUILTIN_O",
        })
        self.assertNotEqual(
            result["CALL_BUILTIN_FAST"]["fingerprint"],
            result["CALL_BUILTIN_FAST_WITH_KEYWORDS"]["fingerprint"],
        )


if __name__ == "__main__":
    unittest.main()
