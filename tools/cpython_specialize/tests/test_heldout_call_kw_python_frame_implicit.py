from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutImplicitPythonFrameCallKwTests(unittest.TestCase):
    """Exercise 3.14's pre-record-uop keyword Python-frame protocol."""

    def test_implicit_call_kw_proof_and_refutation_fail_closed(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-3.14-8ece4da"
        cpython_root = Path(os.environ.get("CPYTHON_HELDOUT_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"held-out CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            import tempfile
            from dataclasses import replace
            from pathlib import Path

            from tools.cpython_specialize.cache_construction import (
                CacheConstructionError,
            )
            from tools.cpython_specialize.call_kw_capability_construction import (
                build_bound_method_call_kw_construction_report,
                build_python_frame_call_kw_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofClaimKind,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                call_extended_construction_evidence,
                instantiate_rocq,
                mark_failure_binding_validated,
                mark_positive_binding_validated,
                match_rule,
                normalize_rule,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            reports = {
                "CALL_KW_PY": build_python_frame_call_kw_construction_report(root),
                "CALL_KW_BOUND_METHOD": (
                    build_bound_method_call_kw_construction_report(root)
                ),
            }
            expected = {
                "CALL_KW_PY": {
                    "execution": "keyword-python-implicit-stack",
                    "status": "proved",
                    "variant": "keyword-direct-python-implicit-stack",
                    "template": "call.keyword-python-frame-entry.v1",
                    "claim": ProofClaimKind.REFINEMENT,
                    "artifact": (
                        "sequential/cpython_call/generated/CallKwPyExtracted.v"
                    ),
                },
                "CALL_KW_BOUND_METHOD": {
                    "execution": "keyword-bound-method-implicit-stack",
                    "status": "refuted",
                    "variant": (
                        "keyword-bound-missing-recursion-implicit-stack"
                    ),
                    "template": (
                        "call.frame-entry-missing-recursion-guard.v1"
                    ),
                    "claim": ProofClaimKind.REFINEMENT_REFUTATION,
                    "artifact": (
                        "sequential/cpython_call/generated/"
                        "CallKwBoundMethodFailureExtracted.v"
                    ),
                },
            }

            results = {}
            for name, case in expected.items():
                report = reports[name]
                execution = report.execution
                assert execution.variant_id == case["execution"]
                assert execution.fast_inputs == ()
                assert execution.macro_parts[0] == "unused/1"
                assert execution.guards[0] == (
                    "_CHECK_PEP_523",
                    "tstate -> interp -> eval_frame",
                    (),
                )
                assert report.verification_result.status == case["status"]
                assert report.generic_recursion.generic_entry_checks_recursion
                assert (
                    report.generic_recursion.specialized_push_decrements_without_check
                )

                rule = extract_from_session(session, name)
                evidence = call_extended_construction_evidence(
                    rule, call_kw_report=report
                )
                assert evidence.variant_id == case["variant"]
                assert evidence.execution_protocol.endswith(
                    "+implicit-macro-stack-boundary"
                )
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == case["template"]

                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq=case["artifact"],
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                assert provisional.proof_status is ProofStatus.OPEN
                assert provisional.trust_status is TrustStatus.CONTRACTS_USED
                assert provisional.claim_kind is case["claim"]
                assert provisional.fact_provenance_validation_status == "passed"
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                if case["claim"] is ProofClaimKind.REFINEMENT:
                    assert (
                        "extracted_conditional_contextual_refinement"
                        in generated
                    )
                    validated = mark_positive_binding_validated(
                        provisional, generated
                    )
                    assert validated.positive_binding_validation_status == "passed"
                else:
                    assert "extracted_failure_region" in generated
                    assert "bug_classification : bool := false" in generated
                    validated = mark_failure_binding_validated(
                        provisional, generated
                    )
                    assert validated.failure_binding_validation_status == "passed"

                renamed = replace(rule, name=f"ALPHA_{name}", opcode=65515)
                assert normalize_rule(
                    renamed, construction_evidence=evidence
                ).fingerprint() == normalize_rule(
                    rule, construction_evidence=evidence
                ).fingerprint()
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE
                instantiate_rocq(
                    renamed,
                    construction_evidence=evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )

                body_token = "LOAD_IP ( 0 )"
                assert body_token in rule.fast_action.body
                mutations = (
                    replace(
                        rule,
                        guards=(
                            replace(
                                rule.guards[0],
                                condition="tstate -> interp -> MUTATED",
                            ),
                            *rule.guards[1:],
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            body=rule.fast_action.body.replace(
                                body_token, "LOAD_PC ( 0 )"
                            ),
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action, inputs=("unexpected",)
                        ),
                    ),
                    replace(
                        rule,
                        runtime_effects=(
                            replace(
                                rule.runtime_effects[0],
                                classification="allocation_failure",
                            ),
                            *rule.runtime_effects[1:],
                        ),
                    ),
                )
                for index, changed in enumerate(mutations):
                    status = match_rule(
                        changed, construction_evidence=evidence
                    ).status
                    assert status is MatchStatus.UNSUPPORTED, (
                        name,
                        index,
                        status,
                    )

                wrong_evidence = replace(
                    evidence,
                    execution_protocol="mutated-frame-protocol",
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

                changed_report = replace(
                    report,
                    execution=replace(
                        report.execution,
                        fast_inputs=("func", "self", "args", "kwnames"),
                    ),
                )
                try:
                    call_extended_construction_evidence(
                        rule, call_kw_report=changed_report
                    )
                except ValueError as error:
                    assert "execution evidence changed" in str(error)
                else:
                    raise AssertionError(
                        "mutated CALL_KW execution report accepted"
                    )

                results[name] = {
                    "variant": evidence.variant_id,
                    "claim": provisional.claim_kind.value,
                    "fingerprint": normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                }

            specialize = root / "Python" / "specialize.c"
            source = specialize.read_text()
            original = "if (_PyInterpreterState_GET()->eval_frame) {"
            assert original in source
            with tempfile.TemporaryDirectory() as temporary:
                changed_source = Path(temporary) / "specialize.c"
                changed_source.write_text(
                    source.replace(
                        original,
                        "if (_PyInterpreterState_GET()->eval_frame != NULL) {",
                    )
                )
                try:
                    build_bound_method_call_kw_construction_report(
                        root, specialize_source=changed_source
                    )
                except CacheConstructionError as error:
                    assert "PEP 523 protocol changed" in str(error)
                else:
                    raise AssertionError("mutated PEP 523 installer accepted")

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
                "held-out implicit Python-frame CALL_KW subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result), {"CALL_KW_PY", "CALL_KW_BOUND_METHOD"}
        )
        self.assertNotEqual(
            result["CALL_KW_PY"]["fingerprint"],
            result["CALL_KW_BOUND_METHOD"]["fingerprint"],
        )
        self.assertEqual(
            result["CALL_KW_PY"]["claim"], "refinement"
        )
        self.assertEqual(
            result["CALL_KW_BOUND_METHOD"]["claim"],
            "refinement-refutation",
        )


if __name__ == "__main__":
    unittest.main()
