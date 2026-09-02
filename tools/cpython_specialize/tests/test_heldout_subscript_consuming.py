from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutConsumingSubscriptTests(unittest.TestCase):
    """Exercise 3.14's operand-consuming direct NB_SUBSCR protocols."""

    def test_consuming_subscripts_prove_and_mutations_fail_closed(self) -> None:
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
            from tools.cpython_specialize.generic_path_ir import (
                extract_subscript_guard_directed_generic_path,
            )
            from tools.cpython_specialize.ir import UopPart
            from tools.cpython_specialize.templates import (
                MatchStatus,
                ProofStatus,
                SubscriptEvidence,
                TrustStatus,
                build_proof_plan,
                generic_operation_evidence,
                instantiate_rocq,
                match_rule,
                normalize_rule,
                subscript_evidence,
            )
            from tools.cpython_specialize.templates.artifacts import artifact_for_plan
            from tools.cpython_specialize.templates.proof_validation import (
                mark_positive_binding_validated,
            )

            root = Path(sys.argv[1])
            session = analyze_cpython(root)
            installations = build_installation_report(root)
            names = (
                "BINARY_OP_SUBSCR_DICT",
                "BINARY_OP_SUBSCR_LIST_INT",
                "BINARY_OP_SUBSCR_LIST_SLICE",
                "BINARY_OP_SUBSCR_STR_INT",
                "BINARY_OP_SUBSCR_TUPLE_INT",
            )
            rules = {name: extract_from_session(session, name) for name in names}
            generic = {
                name: generic_operation_evidence(rule, installations)
                for name, rule in rules.items()
            }
            evidence = {
                name: subscript_evidence(rule, installations)
                for name, rule in rules.items()
            }
            generic_paths = {
                name: extract_subscript_guard_directed_generic_path(
                    rule,
                    root,
                    evidence[name],
                )
                for name, rule in rules.items()
            }
            expected_variants = {
                "BINARY_OP_SUBSCR_DICT": ("exact-dict-consuming", "KExactDict"),
                "BINARY_OP_SUBSCR_LIST_INT": (
                    "list-nonnegative-int-consuming",
                    "KListNonnegativeInt",
                ),
                "BINARY_OP_SUBSCR_LIST_SLICE": (
                    "list-slice-consuming",
                    "KListSlice",
                ),
                "BINARY_OP_SUBSCR_STR_INT": (
                    "unicode-int-consuming",
                    "KUnicodeInt",
                ),
                "BINARY_OP_SUBSCR_TUPLE_INT": (
                    "tuple-int-consuming",
                    "KTupleInt",
                ),
            }
            expected_artifacts = {
                "BINARY_OP_SUBSCR_DICT": "BinaryOpSubscrDictExtracted.v",
                "BINARY_OP_SUBSCR_LIST_INT": "BinaryOpSubscrListIntExtracted.v",
                "BINARY_OP_SUBSCR_LIST_SLICE": "BinaryOpSubscrListSliceExtracted.v",
                "BINARY_OP_SUBSCR_STR_INT": "BinaryOpSubscrStrIntExtracted.v",
                "BINARY_OP_SUBSCR_TUPLE_INT": "BinaryOpSubscrTupleIntExtracted.v",
            }

            def check_positive(name, rule, *, source_bound):
                item_generic = generic[name]
                item_evidence = evidence[name]
                match = match_rule(
                    rule,
                    item_generic,
                    subscript_evidence=item_evidence,
                )
                assert match.status is MatchStatus.UNIQUE, (name, match)
                assert match.selected_template == "subscript.direct.v1"
                variant, kind = expected_variants[name]
                assert item_evidence.variant_id == variant
                assert dict(match.bindings)["subscript_kind"] == kind
                provisional = build_proof_plan(
                    rule,
                    generic_evidence=item_generic,
                    subscript_evidence=item_evidence,
                    generated_rocq="generated.v",
                    kernel_artifact="proof.vo",
                    generated_rocq_sha256="test",
                    source_root=root if source_bound else None,
                )
                generated = instantiate_rocq(
                    rule,
                    generic_evidence=item_generic,
                    subscript_evidence=item_evidence,
                    generic_path_ir=(
                        generic_paths[name] if source_bound else None
                    ),
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                )
                validated = mark_positive_binding_validated(provisional, generated)
                assert validated.positive_binding_validation_status == "passed"
                artifact = artifact_for_plan(validated)
                assert artifact is not None
                assert artifact.generated_rocq.endswith(expected_artifacts[name])
                return match

            results = {}
            for name, rule in rules.items():
                match = check_positive(name, rule, source_bound=True)
                results[name] = dict(match.bindings)["subscript_kind"]

                uop_names = {
                    part.name for part in rule.parts if isinstance(part, UopPart)
                }
                mapping = {
                    old: f"_ALPHA_SUBSCRIPT_UOP_{index}"
                    for index, old in enumerate(sorted(uop_names))
                }
                action_uop = mapping[rule.fast_action.uop]
                renamed = replace(
                    rule,
                    name=f"ALPHA_{name}",
                    opcode=65531,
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
                    runtime_effects=tuple(
                        replace(item, uop=mapping[item.uop])
                        for item in rule.runtime_effects
                    ),
                    fast_action=replace(
                        rule.fast_action,
                        uop=action_uop,
                        trusted_contract=f"trusted:uop:{action_uop}",
                    ),
                )
                assert normalize_rule(
                    renamed,
                    generic[name],
                    subscript_evidence=evidence[name],
                ).fingerprint() == normalize_rule(
                    rule,
                    generic[name],
                    subscript_evidence=evidence[name],
                ).fingerprint()
                # The alpha-renamed rule is a synthetic structural test, not
                # a claim that the renamed symbol occurs in this checkout.
                check_positive(name, renamed, source_bound=False)

            list_rule = rules["BINARY_OP_SUBSCR_LIST_INT"]
            tuple_rule = rules["BINARY_OP_SUBSCR_TUPLE_INT"]
            str_rule = rules["BINARY_OP_SUBSCR_STR_INT"]
            dict_rule = rules["BINARY_OP_SUBSCR_DICT"]
            slice_rule = rules["BINARY_OP_SUBSCR_LIST_SLICE"]
            mutations = (
                replace(
                    list_rule,
                    guards=(
                        replace(list_rule.guards[0], predicate="PyLong_Check"),
                        *list_rule.guards[1:],
                    ),
                ),
                replace(
                    list_rule,
                    guards=list_rule.guards[:2] + list_rule.guards[3:],
                ),
                replace(
                    tuple_rule,
                    fast_action=replace(
                        tuple_rule.fast_action,
                        outputs=tuple_rule.fast_action.outputs + ("extra",),
                    ),
                ),
                replace(
                    str_rule,
                    fast_action=replace(
                        str_rule.fast_action,
                        body=str_rule.fast_action.body.replace(
                            "PyUnicode_READ_CHAR", "MUTATED_UNICODE_READ"
                        ),
                    ),
                ),
                replace(
                    dict_rule,
                    runtime_effects=(
                        replace(dict_rule.runtime_effects[0], primitive="ERROR_NO_POP"),
                    ),
                ),
                replace(
                    slice_rule,
                    fast_action=replace(
                        slice_rule.fast_action,
                        body=slice_rule.fast_action.body.replace(
                            "DECREF_INPUTS", "MUTATED_INPUT_RELEASE"
                        ),
                    ),
                ),
            )
            for changed in mutations:
                result = match_rule(
                    changed,
                    generic[changed.name],
                    subscript_evidence=evidence[changed.name],
                )
                assert result.status is MatchStatus.UNSUPPORTED, (changed.name, result)

            wrong = SubscriptEvidence(
                variant_id="list-int",
                installation_locations=evidence["BINARY_OP_SUBSCR_LIST_INT"].installation_locations,
                provenance=("synthetic retained-stack protocol mutation",),
            )
            assert match_rule(
                list_rule,
                generic["BINARY_OP_SUBSCR_LIST_INT"],
                subscript_evidence=wrong,
            ).status is MatchStatus.UNSUPPORTED

            missing_contract = replace(
                slice_rule,
                fast_action=replace(slice_rule.fast_action, trusted_contract=""),
            )
            assert match_rule(
                missing_contract,
                generic["BINARY_OP_SUBSCR_LIST_SLICE"],
                subscript_evidence=evidence["BINARY_OP_SUBSCR_LIST_SLICE"],
            ).status is MatchStatus.UNIQUE
            missing_plan = build_proof_plan(
                missing_contract,
                generic_evidence=generic["BINARY_OP_SUBSCR_LIST_SLICE"],
                subscript_evidence=evidence["BINARY_OP_SUBSCR_LIST_SLICE"],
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
            timeout=240,
        )
        if completed.returncode != 0:
            self.fail(
                "held-out subscript subprocess failed:\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        result = json.loads(completed.stdout)
        self.assertEqual(
            set(result.values()),
            {"KExactDict", "KListNonnegativeInt", "KListSlice", "KUnicodeInt", "KTupleInt"},
        )


if __name__ == "__main__":
    unittest.main()
