from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutActionDeoptUnpackTests(unittest.TestCase):
    """Exercise 3.14's action-internal DEOPT arity protocol for UNPACK."""

    def test_action_deopt_unpack_proves_and_mutations_fail_closed(self) -> None:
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
            from tools.cpython_specialize.ir import UopPart
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                TrustStatus,
                UnpackSequenceEvidence,
                build_proof_plan,
                instantiate_rocq,
                match_rule,
                normalize_rule,
                unpack_sequence_evidence,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )
            from tools.cpython_specialize.unpack_installation import (
                build_unpack_installation_report,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            installations = build_unpack_installation_report(root)
            names = ("UNPACK_SEQUENCE_TUPLE", "UNPACK_SEQUENCE_TWO_TUPLE")
            rules = {name: extract_from_session(session, name) for name in names}
            evidence = {
                name: unpack_sequence_evidence(rule, installations)
                for name, rule in rules.items()
            }
            expected_templates = {
                "UNPACK_SEQUENCE_TUPLE": (
                    "sequence.unpack-exact-tuple-action-deopt.v1"
                ),
                "UNPACK_SEQUENCE_TWO_TUPLE": (
                    "sequence.unpack-exact-two-tuple-action-deopt.v1"
                ),
            }
            expected_artifacts = {
                "UNPACK_SEQUENCE_TUPLE": (
                    "sequential/cpython_unpack_tuple/generated/"
                    "UnpackSequenceTupleExtracted.v"
                ),
                "UNPACK_SEQUENCE_TWO_TUPLE": (
                    "sequential/cpython_unpack_tuple/generated/"
                    "UnpackSequenceTwoTupleExtracted.v"
                ),
            }
            results = {}
            for name, rule in rules.items():
                item_evidence = evidence[name]
                match = match_rule(rule, unpack_evidence=item_evidence)
                assert match.status is MatchStatus.UNIQUE, match
                assert match.selected_template == expected_templates[name]
                assert tuple(guard.exit_kind for guard in rule.guards) == (
                    "EXIT_IF",
                    "DEOPT_IF",
                )

                provisional = build_proof_plan(
                    rule,
                    unpack_evidence=item_evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root,
                )
                generated = instantiate_rocq(
                    rule,
                    unpack_evidence=item_evidence,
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
                assert artifact.generated_rocq == expected_artifacts[name]

                uop_names = {
                    part.name
                    for part in rule.parts
                    if isinstance(part, UopPart)
                }
                mapping = {
                    old: f"_ALPHA_UNPACK_UOP_{index}"
                    for index, old in enumerate(sorted(uop_names))
                }
                renamed_action = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name="ALPHA_ACTION_DEOPT_UNPACK",
                    opcode=65533,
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
                    normalize_rule(renamed, unpack_evidence=item_evidence).fingerprint()
                    == normalize_rule(rule, unpack_evidence=item_evidence).fingerprint()
                )
                assert match_rule(
                    renamed, unpack_evidence=item_evidence
                ).status is MatchStatus.UNIQUE
                assert "ALPHA_ACTION_DEOPT_UNPACK" in instantiate_rocq(
                    renamed, unpack_evidence=item_evidence
                )
                results[name] = match.selected_template

            tuple_rule = rules["UNPACK_SEQUENCE_TUPLE"]
            two_rule = rules["UNPACK_SEQUENCE_TWO_TUPLE"]
            mutations = (
                replace(
                    tuple_rule,
                    guards=(
                        replace(tuple_rule.guards[0], predicate="PyTuple_Check"),
                        tuple_rule.guards[1],
                    ),
                ),
                replace(tuple_rule, guards=tuple_rule.guards[:1]),
                replace(
                    tuple_rule,
                    guards=(
                        tuple_rule.guards[0],
                        replace(tuple_rule.guards[1], exit_kind="ERROR_IF"),
                    ),
                ),
                replace(
                    two_rule,
                    fast_action=replace(
                        two_rule.fast_action,
                        outputs=two_rule.fast_action.outputs + ("extra",),
                    ),
                ),
                replace(
                    two_rule,
                    fast_action=replace(
                        two_rule.fast_action,
                        body=two_rule.fast_action.body.replace(
                            "PyTuple_GET_ITEM", "PyTuple_FETCH_ITEM_MUTATED"
                        ),
                    ),
                ),
            )
            for changed in mutations:
                changed_evidence = evidence[changed.name]
                mutation_match = match_rule(
                    changed, unpack_evidence=changed_evidence
                )
                assert mutation_match.status is MatchStatus.UNSUPPORTED, (
                    changed.name,
                    mutation_match,
                )

            wrong_arity = UnpackSequenceEvidence(
                container_kind=evidence["UNPACK_SEQUENCE_TUPLE"].container_kind,
                arity_mode="fixed",
                fixed_arity=2,
                exact_type_predicate=(
                    evidence["UNPACK_SEQUENCE_TUPLE"].exact_type_predicate
                ),
                arity_gate=evidence["UNPACK_SEQUENCE_TUPLE"].arity_gate,
                provenance=("synthetic arity mutation",),
            )
            assert match_rule(
                tuple_rule, unpack_evidence=wrong_arity
            ).status is MatchStatus.UNSUPPORTED

            missing_contract = replace(
                tuple_rule,
                fast_action=replace(tuple_rule.fast_action, trusted_contract=""),
            )
            assert match_rule(
                missing_contract,
                unpack_evidence=evidence["UNPACK_SEQUENCE_TUPLE"],
            ).status is MatchStatus.UNIQUE
            missing_plan = build_proof_plan(
                missing_contract,
                unpack_evidence=evidence["UNPACK_SEQUENCE_TUPLE"],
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
                "held-out UNPACK subprocess failed:\n"
                f"{completed.stdout}{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            result,
            {
                "UNPACK_SEQUENCE_TUPLE": (
                    "sequence.unpack-exact-tuple-action-deopt.v1"
                ),
                "UNPACK_SEQUENCE_TWO_TUPLE": (
                    "sequence.unpack-exact-two-tuple-action-deopt.v1"
                ),
            },
        )


if __name__ == "__main__":
    unittest.main()
