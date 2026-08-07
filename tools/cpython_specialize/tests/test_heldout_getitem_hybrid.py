from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutHybridGetitemTests(unittest.TestCase):
    """Exercise 3.14's no-record, all-DEOPT Python __getitem__ frame path."""

    def test_hybrid_getitem_proves_and_mutations_fail_closed(self) -> None:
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
            from tools.cpython_specialize.installations import (
                build_installation_report,
            )
            from tools.cpython_specialize.subscript_getitem_construction import (
                build_subscript_getitem_construction_report,
            )
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                generic_operation_evidence,
                getitem_construction_evidence,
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
            rule = extract_from_session(session, "BINARY_OP_SUBSCR_GETITEM")
            installations = build_installation_report(root)
            generic = generic_operation_evidence(rule, installations)
            report = build_subscript_getitem_construction_report(root)
            evidence = getitem_construction_evidence(rule, report)

            assert report.schema_version == 3
            assert report.installation.specialization_gate_protocol == (
                "direct-eval-frame-null"
            )
            assert report.execution.execution_protocol == (
                "python-frame-entry-two-positional-all-deopt"
            )
            assert evidence.variant_id == "python-getitem-frame-all-deopt"

            match = match_rule(rule, generic, construction_evidence=evidence)
            assert match.status is MatchStatus.UNIQUE, match
            assert match.selected_template == "subscript.python-getitem-frame.v1"
            assert dict(match.bindings)["getitem_variant"] == evidence.variant_id
            provisional = build_proof_plan(
                rule,
                generic_evidence=generic,
                construction_evidence=evidence,
                generated_rocq="generated.v",
                kernel_artifact="proof.vo",
                generated_rocq_sha256="test",
                source_root=root,
            )
            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                construction_evidence=evidence,
                fact_provenance_sha256=provisional.fact_provenance_sha256,
            )
            validated = mark_positive_binding_validated(provisional, generated)
            assert validated.positive_binding_validation_status == "passed"
            artifact = artifact_for_plan(validated)
            assert artifact is not None
            assert artifact.generated_rocq.endswith(
                "BinaryOpSubscrGetitemExtracted.v"
            )

            renamed_name = "ALPHA_HYBRID_GETITEM"
            renamed = replace(
                rule,
                name=renamed_name,
                opcode=65530,
                fast_action=replace(
                    rule.fast_action,
                    uop=f"macro:{renamed_name}",
                    trusted_contract=f"trusted:macro:{renamed_name}",
                ),
            )
            assert normalize_rule(
                renamed, generic, construction_evidence=evidence
            ).fingerprint() == normalize_rule(
                rule, generic, construction_evidence=evidence
            ).fingerprint()
            assert match_rule(
                renamed, generic, construction_evidence=evidence
            ).status is MatchStatus.UNIQUE
            assert renamed_name in instantiate_rocq(
                renamed,
                generic_evidence=generic,
                construction_evidence=evidence,
            )

            mutations = (
                replace(
                    rule,
                    guards=(
                        rule.guards[0],
                        replace(rule.guards[1], exit_kind="EXIT_IF"),
                        *rule.guards[2:],
                    ),
                ),
                replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        inputs=("nos", "tos"),
                    ),
                ),
                replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        body=rule.fast_action.body.replace(
                            "_PyFrame_PushUnchecked", "MUTATED_FRAME_PUSH"
                        ),
                    ),
                ),
            )
            for changed in mutations:
                assert match_rule(
                    changed, generic, construction_evidence=evidence
                ).status is MatchStatus.UNSUPPORTED

            wrong_protocol = replace(
                evidence,
                execution_protocol="python-frame-entry-two-positional",
            )
            assert match_rule(
                rule, generic, construction_evidence=wrong_protocol
            ).status is MatchStatus.UNSUPPORTED

            constructor = report.cache_constructor
            wrong_report = replace(
                report,
                cache_constructor=replace(
                    constructor,
                    pointer_store=replace(
                        constructor.pointer_store,
                        target="ht -> _spec_cache . unrelated",
                    ),
                ),
            )
            try:
                getitem_construction_evidence(rule, wrong_report)
            except ValueError as error:
                assert "producer/consumer" in str(error)
            else:
                raise AssertionError("mutated producer/consumer layout accepted")

            missing_contract = replace(
                rule,
                fast_action=replace(rule.fast_action, trusted_contract=""),
            )
            assert match_rule(
                missing_contract, generic, construction_evidence=evidence
            ).status is MatchStatus.UNIQUE
            missing_plan = build_proof_plan(
                missing_contract,
                generic_evidence=generic,
                construction_evidence=evidence,
            )
            assert missing_plan.proof_status is ProofStatus.OPEN
            assert missing_plan.trust_status is TrustStatus.CONTRACT_REQUIRED

            print(json.dumps({
                "variant": evidence.variant_id,
                "template": match.selected_template,
                "artifact": artifact.generated_rocq,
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
                "held-out GETITEM subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(result["variant"], "python-getitem-frame-all-deopt")
        self.assertEqual(result["template"], "subscript.python-getitem-frame.v1")


if __name__ == "__main__":
    unittest.main()
