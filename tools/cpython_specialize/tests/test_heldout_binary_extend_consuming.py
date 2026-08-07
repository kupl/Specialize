from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingBinaryExtendTests(unittest.TestCase):
    """Exercise 3.14's three-field, guard-only descriptor dispatch."""

    def test_consuming_binary_extend_proves_and_mutations_fail_closed(self) -> None:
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

            from tools.cpython_specialize.binary_extend_construction import (
                build_binary_extend_construction_report,
            )
            from tools.cpython_specialize.extractor import (
                analyze_cpython,
                extract_from_session,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                binary_extend_construction_evidence,
                build_proof_plan,
                instantiate_rocq,
                match_rule,
                normalize_rule,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            rule = extract_from_session(session, "BINARY_OP_EXTEND")
            report = build_binary_extend_construction_report(root)
            evidence = binary_extend_construction_evidence(rule, report)

            assert report.schema_version == 2
            assert report.descriptor_layout_protocol == "guard-only-three-field"
            assert len(report.descriptor_rows) == 14
            assert {row.field_count for row in report.descriptor_rows} == {3}
            assert report.guard_step.exit_primitive == "DEOPT_IF"
            assert report.action_step.error_primitive == "ERROR_IF"
            assert evidence.variant_id == (
                "approved-static-descriptor-dispatch-guard-only-consuming"
            )

            match = match_rule(rule, construction_evidence=evidence)
            assert match.status is MatchStatus.UNIQUE, match
            assert match.selected_template == "binary.descriptor-table-dispatch.v1"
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
                fact_provenance_sha256=provisional.fact_provenance_sha256,
            )
            validated = mark_positive_binding_validated(provisional, generated)
            artifact = artifact_for_plan(validated)
            assert artifact is not None

            renamed = replace(rule, name="ALPHA_BINARY_EXTEND", opcode=65519)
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
                    guards=(replace(rule.guards[0], exit_kind="EXIT_IF"),),
                ),
                replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        body=rule.fast_action.body.replace(
                            "DECREF_INPUTS", "MUTATED_CLEANUP"
                        ),
                    ),
                ),
                replace(
                    rule,
                    runtime_effects=(
                        replace(rule.runtime_effects[0], primitive="ERROR_NO_POP"),
                    ),
                ),
            )
            for changed in mutations:
                assert match_rule(
                    changed, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

            wrong_evidence = replace(
                evidence,
                semantic_digest="0" * 64,
            )
            assert match_rule(
                rule, construction_evidence=wrong_evidence
            ).status is MatchStatus.UNSUPPORTED

            wrong_layout = replace(
                report,
                descriptor_layout_protocol="guard-or-exact-types-seven-field",
            )
            try:
                binary_extend_construction_evidence(rule, wrong_layout)
            except ValueError as error:
                assert "layout" in str(error)
            else:
                raise AssertionError("mutated descriptor layout accepted")

            first = report.descriptor_rows[0]
            wrong_rows = replace(
                report,
                descriptor_rows=(
                    replace(first, action="MUTATED_ACTION"),
                    *report.descriptor_rows[1:],
                ),
            )
            try:
                binary_extend_construction_evidence(rule, wrong_rows)
            except ValueError as error:
                assert "table evidence" in str(error)
            else:
                raise AssertionError("mutated descriptor table accepted")

            wrong_generic_join = replace(
                report,
                generic_step=replace(
                    report.generic_step,
                    success_cleanup_protocol="retained-inputs+cleanup-uops",
                ),
            )
            try:
                binary_extend_construction_evidence(rule, wrong_generic_join)
            except ValueError as error:
                assert "action/contract" in str(error)
            else:
                raise AssertionError(
                    "mismatched descriptor generic/action cleanup accepted"
                )

            wrong_layout_fields = replace(
                report,
                descriptor_layout_fields=(
                    *report.descriptor_layout_fields,
                    "PyTypeObject *unexpected_type;",
                ),
            )
            try:
                binary_extend_construction_evidence(rule, wrong_layout_fields)
            except ValueError as error:
                assert "layout" in str(error)
            else:
                raise AssertionError("mutated descriptor layout fields accepted")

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

            print(json.dumps({
                "variant": evidence.variant_id,
                "digest": evidence.semantic_digest,
                "rows": len(report.descriptor_rows),
            }, sort_keys=True))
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
                "held-out BINARY_OP_EXTEND subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(result["rows"], 14)
        self.assertEqual(
            result["digest"],
            "0367b1d64f20b5804db57700440f4022416a838e9870764f3ceebc540b31046b",
        )


if __name__ == "__main__":
    unittest.main()
