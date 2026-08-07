from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingUnicodeAddTests(unittest.TestCase):
    """Exercise 3.14's consuming exact-unicode add protocols."""

    def test_consuming_unicode_add_proves_and_mutations_fail_closed(self) -> None:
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

            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.unicode_add_construction import (
                build_unicode_add_construction_report,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                instantiate_rocq,
                match_rule,
                normalize_rule,
                unicode_add_construction_evidence,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            report = build_unicode_add_construction_report(root)
            assert report.schema_version == 3
            assert report.generic_protocol.success_cleanup_protocol == (
                "consuming-decref-inputs"
            )
            assert report.plain_fast_step.output_arity == 1
            assert report.inplace_fast_step.output_arity == 0
            assert report.inplace_fast_step.guard_exit_primitive == "DEOPT_IF"

            expected = {
                "BINARY_OP_ADD_UNICODE": "exact-string-concat-value-consuming",
                "BINARY_OP_INPLACE_ADD_UNICODE": (
                    "exact-string-inplace-store-observation-consuming"
                ),
            }
            results = {}
            for name, variant in expected.items():
                rule = extract_from_session(session, name)
                evidence = unicode_add_construction_evidence(rule, report)
                assert evidence.variant_id == variant
                match = match_rule(rule, construction_evidence=evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == "binary.unicode-add-exact.v1"
                normalized = normalize_rule(
                    rule, construction_evidence=evidence
                )
                if name == "BINARY_OP_ADD_UNICODE":
                    assert "unicode-add-close-left-before-append" not in (
                        normalized.action.semantic_features
                    )
                provisional = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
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
                artifact = artifact_for_plan(validated)
                assert artifact is not None

                renamed = replace(rule, name=f"ALPHA_{name}", opcode=65520)
                assert normalize_rule(
                    renamed, construction_evidence=evidence
                ).fingerprint() == normalize_rule(
                    rule, construction_evidence=evidence
                ).fingerprint()
                assert match_rule(
                    renamed, construction_evidence=evidence
                ).status is MatchStatus.UNIQUE

                changed_output = replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        outputs=("res", "retained_left"),
                    ),
                )
                assert match_rule(
                    changed_output, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

                changed_effect = replace(
                    rule,
                    runtime_effects=(
                        replace(rule.runtime_effects[0], primitive="ERROR_NO_POP"),
                    ),
                )
                assert match_rule(
                    changed_effect, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

                changed_cleanup = replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        body=rule.fast_action.body.replace(
                            "PyStackRef_CLOSE_SPECIALIZED", "MUTATED_CLOSE",
                        ),
                    ),
                )
                assert match_rule(
                    changed_cleanup, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

                wrong_evidence = replace(
                    evidence,
                    execution_protocol="mutated-unicode-execution",
                )
                assert match_rule(
                    rule, construction_evidence=wrong_evidence
                ).status is MatchStatus.UNSUPPORTED

                if name == "BINARY_OP_INPLACE_ADD_UNICODE":
                    changed_guard = replace(
                        rule,
                        guards=(
                            *rule.guards[:2],
                            replace(rule.guards[2], exit_kind="EXIT_IF"),
                        ),
                    )
                    assert match_rule(
                        changed_guard, construction_evidence=evidence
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
                results[name] = variant

            changed_report = replace(
                report,
                plain_fast_step=replace(
                    report.plain_fast_step, output_arity=3
                ),
            )
            plain_rule = extract_from_session(session, "BINARY_OP_ADD_UNICODE")
            try:
                unicode_add_construction_evidence(plain_rule, changed_report)
            except ValueError as error:
                assert "fast-step" in str(error)
            else:
                raise AssertionError("mutated unicode construction accepted")

            changed_generic_join = replace(
                report,
                generic_protocol=replace(
                    report.generic_protocol,
                    success_cleanup_protocol="retained-inputs+cleanup-uops",
                ),
            )
            try:
                unicode_add_construction_evidence(
                    plain_rule, changed_generic_join
                )
            except ValueError as error:
                assert "fast-step" in str(error)
            else:
                raise AssertionError(
                    "mismatched generic/fast cleanup protocols accepted"
                )

            changed_helper = replace(
                report,
                unicode_helpers=replace(
                    report.unicode_helpers,
                    modifiable_helper="mutated_modifiable",
                ),
            )
            try:
                unicode_add_construction_evidence(plain_rule, changed_helper)
            except ValueError as error:
                assert "helper/slot" in str(error)
            else:
                raise AssertionError("mutated unicode helper accepted")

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
                "held-out unicode-add subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(len(result), 2)


if __name__ == "__main__":
    unittest.main()
