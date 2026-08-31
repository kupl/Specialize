from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingNonPythonCallTests(unittest.TestCase):
    """Exercise 3.14's positional and keyword PyObject_Vectorcall protocol."""

    def test_consuming_non_python_calls_prove_and_mutations_fail_closed(self) -> None:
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
                build_non_python_general_call_construction_report,
            )
            from tools.cpython_specialize.call_kw_capability_construction import (
                build_non_python_call_kw_construction_report,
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
                call_extended_construction_evidence,
                call_non_python_construction_evidence,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.capabilities import (
                CALL_KW_NON_PYTHON_CAPABILITY,
                CALL_NON_PYTHON_GENERAL_CAPABILITY,
                call_capability,
                call_kw_capability,
            )
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            positional_report = build_non_python_general_call_construction_report(root)
            keyword_report = build_non_python_call_kw_construction_report(root)
            assert positional_report.remaining_trusted_contracts[0] == (
                "consuming-pyobject-vectorcall-agrees-with-generic-call"
            )
            assert "converting keyword-call stackrefs" in (
                keyword_report.remaining_trusted_contracts[0]
            )

            cases = {
                "CALL_NON_PY_GENERAL": {
                    "capability": CALL_NON_PYTHON_GENERAL_CAPABILITY,
                    "capability_of": call_capability,
                    "evidence": lambda rule: call_non_python_construction_evidence(
                        rule, positional_report
                    ),
                    "variant": "general-vectorcall-consuming",
                    "template": "call.non-python-general-vectorcall.v1",
                    "kind_binding": ("call_non_python_kind", "GeneralVectorcall"),
                    "direct_boundary": "source-assembled-specialized-transition",
                },
                "CALL_KW_NON_PY": {
                    "capability": CALL_KW_NON_PYTHON_CAPABILITY,
                    "capability_of": call_kw_capability,
                    "evidence": lambda rule: call_extended_construction_evidence(
                        rule, call_kw_report=keyword_report
                    ),
                    "variant": "keyword-non-python-vectorcall-consuming",
                    "template": "call.keyword-non-python-vectorcall.v1",
                    "kind_binding": ("call_extended_kind", "KeywordNonPython"),
                    "direct_boundary": "source-assembled-specialized-transition",
                },
            }

            results = {}
            for name, case in cases.items():
                rule = extract_from_session(session, name)
                assert case["capability_of"](rule) == case["capability"]
                evidence = case["evidence"](rule)
                assert evidence.variant_id == case["variant"]
                assert "consuming-cleanup" in evidence.execution_protocol

                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == case["template"]
                key, expected_kind = case["kind_binding"]
                assert dict(match.bindings)[key] == expected_kind

                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                assert provisional.trust_status is TrustStatus.CONTRACTS_USED
                assert case["direct_boundary"] in {
                    item.semantic_boundary for item in provisional.contracts
                }
                generated = instantiate_rocq(
                    rule,
                    construction_evidence=evidence,
                    fact_provenance_sha256=provisional.fact_provenance_sha256,
                    generic_path_ir=provisional.generic_path_ir,
                )
                validated = mark_positive_binding_validated(provisional, generated)
                assert artifact_for_plan(validated) is not None

                renamed = replace(rule, name=f"ALPHA_{name}", opcode=65517)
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
                    fact_provenance_sha256=provisional.fact_provenance_sha256,
                    generic_path_ir=provisional.generic_path_ir,
                )

                mutations = (
                    replace(
                        rule,
                        guards=(
                            replace(
                                rule.guards[0],
                                condition="PyFunction_Check ( MUTATED )",
                            ),
                            *rule.guards[1:],
                        ),
                    ),
                    replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            body=rule.fast_action.body.replace(
                                "PyObject_Vectorcall",
                                "MUTATED_Vectorcall",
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
                for index, changed in enumerate(mutations):
                    changed_status = match_rule(
                        changed, construction_evidence=evidence
                    ).status
                    assert changed_status is MatchStatus.UNSUPPORTED, (
                        name, index, changed_status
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
                    "variant": evidence.variant_id,
                    "fingerprint": normalize_rule(
                        rule, construction_evidence=evidence
                    ).fingerprint(),
                }

            positional_rule = extract_from_session(session, "CALL_NON_PY_GENERAL")
            changed_positional = replace(
                positional_report,
                action=replace(
                    positional_report.action,
                    fast_outputs=("res", "retained_callable"),
                ),
            )
            try:
                call_non_python_construction_evidence(
                    positional_rule, changed_positional
                )
            except ValueError as error:
                assert "semantic component changed" in str(error)
            else:
                raise AssertionError("mutated positional execution report accepted")

            keyword_rule = extract_from_session(session, "CALL_KW_NON_PY")
            changed_keyword = replace(
                keyword_report,
                execution=replace(
                    keyword_report.execution,
                    fast_outputs=("res", "retained_callable"),
                ),
            )
            try:
                call_extended_construction_evidence(
                    keyword_rule, call_kw_report=changed_keyword
                )
            except ValueError as error:
                assert "execution evidence changed" in str(error)
            else:
                raise AssertionError("mutated keyword execution report accepted")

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
                "held-out consuming non-Python-call subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result), {"CALL_NON_PY_GENERAL", "CALL_KW_NON_PY"}
        )
        self.assertNotEqual(
            result["CALL_NON_PY_GENERAL"]["fingerprint"],
            result["CALL_KW_NON_PY"]["fingerprint"],
        )


if __name__ == "__main__":
    unittest.main()
