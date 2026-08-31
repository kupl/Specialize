from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingTruthinessTests(unittest.TestCase):
    """Exercise 3.14's consuming exact-value and ALWAYS_TRUE protocols."""

    def test_consuming_truthiness_proves_and_mutations_fail_closed(self) -> None:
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
                MatchStatus,
                ProofStatus,
                TrustStatus,
                always_true_construction_evidence,
                build_proof_plan,
                instantiate_rocq,
                match_rule,
                normalize_rule,
                truthiness_evidence,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )
            from tools.cpython_specialize.to_bool_construction import (
                build_to_bool_always_true_construction_report,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            installations = build_installation_report(root)
            exact_names = ("TO_BOOL_INT", "TO_BOOL_LIST", "TO_BOOL_STR")
            rules = {
                name: extract_from_session(session, name)
                for name in (*exact_names, "TO_BOOL_ALWAYS_TRUE")
            }
            evidence = {
                name: truthiness_evidence(rules[name], installations)
                for name in exact_names
            }
            construction_report = (
                build_to_bool_always_true_construction_report(root)
            )
            always_evidence = always_true_construction_evidence(
                rules["TO_BOOL_ALWAYS_TRUE"], construction_report
            )
            assert construction_report.schema_version == 3
            assert construction_report.execution.protocol_variant == (
                "validated-heap-type-always-true-compact-consuming"
            )

            expected_kinds = {
                "TO_BOOL_INT": "KIntExact",
                "TO_BOOL_LIST": "KList",
                "TO_BOOL_STR": "KString",
            }
            expected_artifacts = {
                "TO_BOOL_INT": "ToBoolIntExtracted.v",
                "TO_BOOL_LIST": "ToBoolListExtracted.v",
                "TO_BOOL_STR": "ToBoolStrExtracted.v",
                "TO_BOOL_ALWAYS_TRUE": "ToBoolAlwaysTrueExtracted.v",
            }
            results = {}

            def check_positive(name, rule, *, truth=None, construction=None):
                match = match_rule(
                    rule,
                    truth_evidence=truth,
                    construction_evidence=construction,
                )
                assert match.status is MatchStatus.UNIQUE, match
                plan = build_proof_plan(
                    rule,
                    truth_evidence=truth,
                    construction_evidence=construction,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    # Alpha-renamed rules exercise name-independent EffectIR
                    # matching only.  Their synthetic uop names deliberately
                    # do not occur in the held-out CPython source and therefore
                    # cannot carry a source-bound GenericPathIR receipt.
                    source_root=(
                        None if rule.name.startswith("ALPHA_") else root
                    ),
                )
                generated = instantiate_rocq(
                    rule,
                    truth_evidence=truth,
                    construction_evidence=construction,
                    fact_provenance_sha256=plan.fact_provenance_sha256,
                    generic_path_ir=plan.generic_path_ir,
                )
                validated = mark_positive_binding_validated(plan, generated)
                assert validated.positive_binding_validation_status == "passed"
                artifact = artifact_for_plan(validated)
                assert artifact is not None
                assert artifact.generated_rocq.endswith(expected_artifacts[name])
                return match, generated

            for name in exact_names:
                match, _ = check_positive(
                    name, rules[name], truth=evidence[name]
                )
                assert match.selected_template == "truthiness.exact-value.v1"
                assert dict(match.bindings)["truth_kind"] == expected_kinds[name]
                results[name] = match.selected_template

            always_match, always_generated = check_positive(
                "TO_BOOL_ALWAYS_TRUE",
                rules["TO_BOOL_ALWAYS_TRUE"],
                construction=always_evidence,
            )
            assert always_match.selected_template == (
                "truthiness.type-version-always-true.v1"
            )
            assert dict(always_match.bindings)["always_true_variant"] == (
                "validated-heap-type-always-true-compact-consuming"
            )
            assert construction_report.execution.fast_uop in always_generated
            results["TO_BOOL_ALWAYS_TRUE"] = always_match.selected_template

            def alpha_rename(rule, prefix):
                uop_names = {
                    part.name for part in rule.parts if isinstance(part, UopPart)
                }
                mapping = {
                    old: f"_{prefix}_{index}"
                    for index, old in enumerate(sorted(uop_names))
                }
                action = rule.fast_action
                if action.uop in mapping:
                    renamed_action = mapping[action.uop]
                    trusted = action.trusted_contract
                    if trusted == f"trusted:uop:{action.uop}":
                        trusted = f"trusted:uop:{renamed_action}"
                    action = replace(
                        action, uop=renamed_action, trusted_contract=trusted
                    )
                return replace(
                    rule,
                    name=f"ALPHA_{rule.name}",
                    opcode=65532,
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
                    fast_action=action,
                )

            for name in exact_names:
                renamed = alpha_rename(rules[name], "TRUTH_UOP")
                assert normalize_rule(
                    renamed, truth_evidence=evidence[name]
                ).fingerprint() == normalize_rule(
                    rules[name], truth_evidence=evidence[name]
                ).fingerprint()
                check_positive(name, renamed, truth=evidence[name])

            renamed_always = alpha_rename(
                rules["TO_BOOL_ALWAYS_TRUE"], "ALWAYS_TRUE_UOP"
            )
            assert normalize_rule(
                renamed_always, construction_evidence=always_evidence
            ).fingerprint() == normalize_rule(
                rules["TO_BOOL_ALWAYS_TRUE"],
                construction_evidence=always_evidence,
            ).fingerprint()
            check_positive(
                "TO_BOOL_ALWAYS_TRUE",
                renamed_always,
                construction=always_evidence,
            )

            int_rule = rules["TO_BOOL_INT"]
            list_rule = rules["TO_BOOL_LIST"]
            str_rule = rules["TO_BOOL_STR"]
            exact_mutations = (
                replace(
                    int_rule,
                    guards=(
                        replace(int_rule.guards[0], predicate="PyLong_Check"),
                    ),
                ),
                replace(
                    list_rule,
                    fast_action=replace(
                        list_rule.fast_action,
                        outputs=list_rule.fast_action.outputs + ("extra",),
                    ),
                ),
                replace(
                    str_rule,
                    fast_action=replace(
                        str_rule.fast_action,
                        body=str_rule.fast_action.body.replace(
                            "PyStackRef_CLOSE", "PyStackRef_RELEASE_MUTATED"
                        ),
                    ),
                ),
            )
            for changed in exact_mutations:
                assert match_rule(
                    changed, truth_evidence=evidence[changed.name]
                ).status is MatchStatus.UNSUPPORTED

            always_rule = rules["TO_BOOL_ALWAYS_TRUE"]
            changed_parts = []
            for part in always_rule.parts:
                if isinstance(part, UopPart) and part.name == always_rule.guards[0].uop:
                    part = replace(
                        part,
                        caches=(replace(part.caches[0], size=1),),
                    )
                changed_parts.append(part)
            always_mutations = (
                replace(always_rule, parts=tuple(changed_parts)),
                replace(
                    always_rule,
                    fast_action=replace(
                        always_rule.fast_action,
                        body=always_rule.fast_action.body.replace(
                            "PyStackRef_CLOSE", "PyStackRef_RELEASE_MUTATED"
                        ),
                    ),
                ),
            )
            for changed in always_mutations:
                assert match_rule(
                    changed, construction_evidence=always_evidence
                ).status is MatchStatus.UNSUPPORTED
            assert match_rule(
                always_rule,
                construction_evidence=replace(
                    always_evidence,
                    execution_protocol="version-guard+mutated",
                ),
            ).status is MatchStatus.UNSUPPORTED

            for name, item_evidence in (
                ("TO_BOOL_INT", evidence["TO_BOOL_INT"]),
                ("TO_BOOL_ALWAYS_TRUE", always_evidence),
            ):
                rule = rules[name]
                missing = replace(
                    rule,
                    fast_action=replace(rule.fast_action, trusted_contract=""),
                )
                kwargs = (
                    {"truth_evidence": item_evidence}
                    if name == "TO_BOOL_INT"
                    else {"construction_evidence": item_evidence}
                )
                assert match_rule(missing, **kwargs).status is MatchStatus.UNIQUE
                plan = build_proof_plan(missing, **kwargs)
                assert plan.proof_status is ProofStatus.OPEN
                assert plan.trust_status is TrustStatus.CONTRACT_REQUIRED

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
                f"held-out truthiness subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(set(result), {
            "TO_BOOL_INT",
            "TO_BOOL_LIST",
            "TO_BOOL_STR",
            "TO_BOOL_ALWAYS_TRUE",
        })


if __name__ == "__main__":
    unittest.main()
