from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingComparisonTests(unittest.TestCase):
    """Exercise 3.14's guard-split, input-consuming COMPARE_OP family."""

    def test_consuming_comparison_proves_and_mutations_fail_closed(self) -> None:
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
            from tools.cpython_specialize.ir import UopPart
            from tools.cpython_specialize.templates import (
                ComparisonEvidence,
                MatchStatus,
                ProofStatus,
                TrustStatus,
                build_proof_plan,
                comparison_evidence,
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
            installations = build_installation_report(root)
            names = ("COMPARE_OP_INT", "COMPARE_OP_FLOAT", "COMPARE_OP_STR")
            rules = {name: extract_from_session(session, name) for name in names}
            evidence = {
                name: comparison_evidence(rule, installations)
                for name, rule in rules.items()
            }
            expected_kinds = {
                "COMPARE_OP_INT": "CInt",
                "COMPARE_OP_FLOAT": "CFloat",
                "COMPARE_OP_STR": "CString",
            }
            results = {}
            for name, rule in rules.items():
                item_evidence = evidence[name]
                match = match_rule(rule, comparison_evidence=item_evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == (
                    "comparison.exact-value-consuming.v1"
                )
                assert dict(match.bindings)["comparison_kind"] == expected_kinds[name]

                provisional = build_proof_plan(
                    rule,
                    comparison_evidence=item_evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                generated = instantiate_rocq(
                    rule,
                    comparison_evidence=item_evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                validated = mark_positive_binding_validated(
                    provisional, generated
                )
                assert validated.positive_binding_validation_status == "passed"
                artifact = artifact_for_plan(validated)
                assert artifact is not None

                uop_names = {
                    part.name
                    for part in rule.parts
                    if isinstance(part, UopPart)
                }
                mapping = {
                    old: f"_ALPHA_COMPARE_UOP_{index}"
                    for index, old in enumerate(sorted(uop_names))
                }
                renamed_action = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name="ALPHA_CONSUMING_COMPARE",
                    opcode=65534,
                    parts=tuple(
                        replace(part, name=mapping[part.name])
                        if isinstance(part, UopPart)
                        else part
                        for part in rule.parts
                    ),
                    guards=tuple(
                        replace(guard, uop=mapping[guard.uop])
                        for guard in rule.guards
                    ),
                    exits=tuple(
                        replace(item, uop=mapping[item.uop])
                        for item in rule.exits
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=renamed_action,
                        trusted_contract=f"trusted:uop:{renamed_action}",
                    ),
                )
                assert (
                    normalize_rule(
                        renamed, comparison_evidence=item_evidence
                    ).fingerprint()
                    == normalize_rule(
                        rule, comparison_evidence=item_evidence
                    ).fingerprint()
                )
                assert match_rule(
                    renamed, comparison_evidence=item_evidence
                ).status is MatchStatus.UNIQUE
                assert "ALPHA_CONSUMING_COMPARE" in instantiate_rocq(
                    renamed, comparison_evidence=item_evidence
                )
                results[name] = {
                    "kind": expected_kinds[name],
                    "artifact": artifact.generated_rocq,
                }

            int_rule = rules["COMPARE_OP_INT"]
            float_rule = rules["COMPARE_OP_FLOAT"]
            str_rule = rules["COMPARE_OP_STR"]
            mutations = (
                replace(
                    int_rule,
                    guards=(
                        replace(int_rule.guards[0], predicate="PyLong_Check"),
                        *int_rule.guards[1:],
                    ),
                ),
                replace(
                    int_rule,
                    guards=int_rule.guards[:2] + int_rule.guards[3:],
                ),
                replace(
                    int_rule,
                    guards=(
                        *int_rule.guards[:2],
                        replace(int_rule.guards[2], exit_kind="EXIT_IF"),
                        int_rule.guards[3],
                    ),
                ),
                replace(
                    float_rule,
                    fast_action=replace(
                        float_rule.fast_action,
                        outputs=float_rule.fast_action.outputs + ("extra",),
                    ),
                ),
                replace(
                    str_rule,
                    fast_action=replace(
                        str_rule.fast_action,
                        body=str_rule.fast_action.body.replace(
                            "_PyUnicode_Equal", "_PyText_Equal_MUTATED"
                        ),
                    ),
                ),
            )
            for changed in mutations:
                mutation_match = match_rule(
                    changed,
                    comparison_evidence=evidence[changed.name],
                )
                assert mutation_match.status is MatchStatus.UNSUPPORTED, (
                    changed.name,
                    mutation_match,
                )

            wrong_selector = ComparisonEvidence(
                value_domain=evidence["COMPARE_OP_STR"].value_domain,
                selector_invariant="all-comparisons",
                installation_locations=(
                    evidence["COMPARE_OP_STR"].installation_locations
                ),
                provenance=("synthetic selector mutation",),
            )
            assert match_rule(
                str_rule, comparison_evidence=wrong_selector
            ).status is MatchStatus.UNSUPPORTED

            missing_contract = replace(
                float_rule,
                fast_action=replace(float_rule.fast_action, trusted_contract=""),
            )
            assert match_rule(
                missing_contract,
                comparison_evidence=evidence["COMPARE_OP_FLOAT"],
            ).status is MatchStatus.UNIQUE
            missing_plan = build_proof_plan(
                missing_contract,
                comparison_evidence=evidence["COMPARE_OP_FLOAT"],
            )
            assert missing_plan.proof_status is ProofStatus.OPEN
            assert missing_plan.trust_status is TrustStatus.CONTRACT_REQUIRED

            print(json.dumps(results, sort_keys=True))
            """
        )
        completed = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out comparison subprocess failed:\n"
                f"{completed.stdout}{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            {item["kind"] for item in result.values()},
            {"CInt", "CFloat", "CString"},
        )
        self.assertEqual(
            {item["artifact"] for item in result.values()},
            {
                "sequential/cpython_compare_op/generated/CompareOpIntExtracted.v",
                "sequential/cpython_compare_op/generated/CompareOpFloatExtracted.v",
                "sequential/cpython_compare_op/generated/CompareOpStrExtracted.v",
            },
        )


if __name__ == "__main__":
    unittest.main()
