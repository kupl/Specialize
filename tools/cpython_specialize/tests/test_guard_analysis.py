from __future__ import annotations
from collections import Counter

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys

from tools.cpython_specialize.guard_analysis import (
    _adapter_kind,
    _build_guard_repair_mutations,
    _build_mutation,
    _build_guard_strengthening,
    _call_alloc_init_runtime_script,
    _call_fixed_purpose_runtime_script,
    _call_one_arg_runtime_script,
    _compare_runtime_script,
    _compile_adapter,
    _contains_runtime_script,
    _guard_strengthening_kind,
    _guard_repair_safe_generalization_recommendations,
    _guard_uop_consumers,
    _safe_generalization_recommendations,
    _shared_recursion_threshold_analysis,
    _subscript_container_runtime_script,
    _subscript_dict_routing_runtime_script,
    _subscript_index_runtime_script,
    _subscript_negative_index_runtime_script,
    _to_bool_runtime_script,
    _unpack_runtime_script,
    _unicode_add_runtime_script,
    build_guard_analysis_report,
    validate_guard_analysis_report,
)
from tools.cpython_specialize.guard_analysis_cli import main as guard_cli_main
from tools.cpython_specialize.templates.manifest import canonical_json, sha256_text


class GuardAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = Path(__file__).resolve().parents[3]
        cls.inventory = (
            cls.project_root
            / "tools/cpython_specialize/generated/CPython315TemplateInventory.json"
        )
        if not cls.inventory.is_file():
            raise unittest.SkipTest("pinned template inventory is unavailable")

    def _report(self) -> dict[str, object]:
        return build_guard_analysis_report(
            self.inventory,
            project_root=self.project_root,
            kernel_check=False,
        )

    def test_all_typed_guard_conjuncts_are_in_the_mutation_denominator(self) -> None:
        report = self._report()
        self.assertEqual(report["rules_total"], 91)
        self.assertEqual(report["rules_with_guard_nsir"], 89)
        self.assertEqual(report["rules_without_guard_nsir"], 2)
        self.assertEqual(report["guard_conjunct_count"], 244)
        self.assertEqual(report["mutation_count"], 278)
        self.assertEqual(report["mutation_coverage"], 1.0)
        self.assertEqual(report["safe_generalization_count"], 0)
        self.assertEqual(report["guard_equivalent_count"], 0)
        self.assertEqual(report["safe_generalization_recommendations"], [])
        self.assertEqual(report["guard_strengthening_candidate_count"], 2)
        self.assertEqual(
            report["guard_strengthening_status"], {"open-obligation": 2}
        )
        self.assertEqual(report["guard_strengthening_count"], 0)
        self.assertEqual(report["guard_strengthening_recommendations"], [])
        self.assertEqual(report["guard_repair_mutation_count"], 4)
        self.assertEqual(
            report["guard_repair_mutation_status"], {"open-obligation": 4}
        )
        self.assertEqual(
            report["guard_repair_safe_generalization_count"], 0
        )
        self.assertEqual(
            report["guard_repair_safe_generalization_recommendations"], []
        )
        shared = report["shared_recursion_threshold_analysis"]
        self.assertEqual(shared["consumer_count"], 6)
        self.assertTrue(shared["coverage_complete"])
        self.assertEqual(
            shared["global_shared_helper_change_status"],
            "open-obligation",
        )
        self.assertIsNone(shared["recommended_patch_scope"])

        self.assertEqual(
            report["original_guard_status"],
            {
                "guard-sufficient": 87,
                "guard-unavailable": 2,
                "insufficient-guard": 2,
            },
        )

    def test_family_grammar_covers_required_mutation_kinds(self) -> None:
        report = self._report()
        kinds = {mutation["mutation_kind"] for mutation in report["mutations"]}
        self.assertTrue(
            {
                "exact-type-to-subclass",
                "version-equality-deletion",
                "descriptor-predicate-deletion",
                "layout-predicate-deletion",
                "recursion-threshold-relaxation",
                "conjunct-deletion",
            }.issubset(kinds)
        )
        for mutation in report["mutations"]:
            self.assertTrue(mutation["conjunct"]["provenance"])
            self.assertEqual(len(mutation["source_rule_sha256"]), 64)
            self.assertEqual(len(mutation["positive_obligation_sha256"]), 64)
            self.assertEqual(len(mutation["negative_obligation_sha256"]), 64)

    def test_guard_deletion_disables_raw_exit_condition(self) -> None:
        report = self._report()
        deletion_kinds = {
            "version-equality-deletion",
            "descriptor-predicate-deletion",
            "layout-predicate-deletion",
            "conjunct-deletion",
        }
        deletions = [
            mutation
            for mutation in report["mutations"]
            if mutation["mutation_kind"] in deletion_kinds
        ]
        self.assertTrue(deletions)
        for mutation in deletions:
            self.assertEqual(
                mutation["conjunct"]["predicate_role"], "exit-condition"
            )
            self.assertEqual(mutation["predicate_role"], "exit-condition")
            self.assertEqual(mutation["mutated_predicate"], "false")
            self.assertEqual(mutation["mutated_guard_atom"], "not(false)")
            self.assertIn("exit_condition=false", mutation["positive_obligation"])

    def test_exact_compact_guard_searches_independent_generalizations(self) -> None:
        report = self._report()
        candidates = {
            mutation["mutation_kind"]
            for mutation in report["mutations"]
            if mutation["opcode"] == "BINARY_OP_ADD_INT"
            and mutation["conjunct"]["uop"] == "_GUARD_TOS_INT"
        }
        self.assertEqual(
            candidates,
            {
                "compactness-deletion",
                "exact-type-to-subclass",
                "exact-and-compact-deletion",
            },
        )

    def test_recommends_only_maximal_proved_generalizations(self) -> None:
        base = {
            "opcode": "BINARY_OP_ADD_INT",
            "conjunct": {"conjunct_id": "c" * 64},
            "original_predicate": "ExactInt && Compact",
            "status": "safe-relaxation",
            "evidence": {
                "theorem": "proved_relaxation",
                "kernel_artifact": "proof.vo",
                "kernel_artifact_sha256": "a" * 64,
            },
        }
        exact = {
            **base,
            "mutation_id": "1" * 64,
            "mutation_kind": "exact-type-to-subclass",
            "mutated_predicate": "Int && Compact",
            "generalization_atoms_removed": ["exactness"],
            "generalization_rank": 1,
        }
        compact = {
            **base,
            "mutation_id": "2" * 64,
            "mutation_kind": "compactness-deletion",
            "mutated_predicate": "ExactInt",
            "generalization_atoms_removed": ["compactness"],
            "generalization_rank": 1,
        }
        joined = {
            **base,
            "mutation_id": "3" * 64,
            "mutation_kind": "exact-and-compact-deletion",
            "mutated_predicate": "Int",
            "generalization_atoms_removed": ["compactness", "exactness"],
            "generalization_rank": 2,
        }
        separate = _safe_generalization_recommendations((exact, compact))
        self.assertEqual(
            {
                item["mutation_kind"]
                for item in separate[0]["maximal_proven_relaxations"]
            },
            {"exact-type-to-subclass", "compactness-deletion"},
        )
        joined_result = _safe_generalization_recommendations(
            (exact, compact, joined)
        )
        self.assertEqual(
            [
                item["mutation_kind"]
                for item in joined_result[0]["maximal_proven_relaxations"]
            ],
            ["exact-and-compact-deletion"],
        )

    def test_open_obligations_are_classified_by_next_required_capability(self) -> None:
        report = self._report()
        self.assertEqual(
            report["open_obligation_reasons"],
            {
                "kernel-check-not-requested": 256,
                "original-guard-insufficient": 8,
                "profile-exclusion-gap": 14,
            },
        )
        self.assertEqual(
            report["open_obligation_by_template"][
            "pure.exact-compact-int-binary.v1"
            ],
            {
                "kernel-check-not-requested": 18,
            },
        )
        self.assertEqual(
            report["open_obligation_by_template"][
                "pure.exact-float-binary.v1"
            ],
            {"kernel-check-not-requested": 6},
        )
        self.assertEqual(
            report["open_obligation_by_template"][
                "comparison.exact-value.v1"
            ],
            {"kernel-check-not-requested": 10},
        )
        self.assertEqual(
            report["open_obligation_by_template"][
                "truthiness.exact-value.v1"
            ],
            {"kernel-check-not-requested": 7},
        )
        self.assertEqual(
            report["open_obligation_by_template"][
                "membership.exact-container-direct.v1"
            ],
            {"kernel-check-not-requested": 2},
        )
        self.assertEqual(
            report["open_obligation_by_template"][
                "binary.unicode-add-exact.v1"
            ],
            {
                "kernel-check-not-requested": 4,
                "profile-exclusion-gap": 1,
            },
        )
        self.assertEqual(
            report["open_obligation_by_template"]["subscript.direct.v1"],
            {
                "kernel-check-not-requested": 29,
                "profile-exclusion-gap": 1,
            },
        )
        profile_excluded = [
            mutation
            for mutation in report["mutations"]
            if mutation["open_obligation_reason"]
            == "profile-exclusion-gap"
        ]
        self.assertEqual(len(profile_excluded), 14)
        self.assertEqual(
            {item["original_predicate"] for item in profile_excluded},
            {
                "res_o == NULL",
                "! LOCK_OBJECT ( seq_o )",
                "! LOCK_OBJECT ( PyStackRef_AsPyObjectBorrow ( value ) )",
                "! LOCK_OBJECT ( owner_o )",
                "! LOCK_OBJECT ( dict )",
                "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o",
                "result < 0",
                "! _PyObject_IsUniquelyReferenced ( ( PyObject * ) r )",
                "_Py_emscripten_signal_clock == 0",
                "frame -> tlbc_index != ( ( _PyThreadStateImpl * ) tstate ) -> tlbc_index",
                "! LOCK_OBJECT ( list )",
                "! LOCK_OBJECT ( self_o )",
            },
        )
        for mutation in report["mutations"]:
            if mutation["status"] in {
                "open-obligation",
                "unsupported-mutation",
            }:
                self.assertIsNotNone(mutation["open_obligation_reason"])
            else:
                self.assertIsNone(mutation["open_obligation_reason"])

    def test_insufficient_original_guard_dominates_all_relaxations(self) -> None:
        report = self._report()
        dominated = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] in {"CALL_EX_PY", "CALL_KW_BOUND_METHOD"}
        ]
        self.assertEqual(len(dominated), 8)
        self.assertTrue(
            all(
                mutation["status"] == "open-obligation"
                and mutation["open_obligation_reason"]
                == "original-guard-insufficient"
                and mutation["evidence"] is None
                for mutation in dominated
            )
        )

    def test_insufficient_call_guards_get_structural_kernel_proved_repairs(
        self,
    ) -> None:
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_EX_PY": "call-ex-python-recursion-guard-strengthening",
            "CALL_KW_BOUND_METHOD": (
                "call-kw-bound-method-recursion-guard-strengthening"
            ),
        }
        shared_consumers = _guard_uop_consumers(
            plans.values(), "_CHECK_RECURSION_REMAINING"
        )
        with tempfile.TemporaryDirectory(prefix="guard-repair-test-") as tmp:
            for opcode, expected_kind in expected.items():
                plan = plans[opcode]
                self.assertEqual(_guard_strengthening_kind(plan), expected_kind)

                renamed = deepcopy(plan)
                renamed["opcode"] = f"RENAMED_{opcode}"
                renamed["template_id"] = "call.new-repair-dialect.v9"
                self.assertEqual(
                    _guard_strengthening_kind(renamed), expected_kind
                )

                unsupported = deepcopy(renamed)
                unsupported["template_bindings"] = [
                    (
                        key,
                        "unknown-frame-transfer"
                        if key == "execution_protocol"
                        else value,
                    )
                    for key, value in unsupported["template_bindings"]
                ]
                self.assertIsNone(_guard_strengthening_kind(unsupported))

                candidate = _build_guard_strengthening(
                    plan=plan,
                    project_root=self.project_root,
                    artifact_root=Path(tmp),
                    kernel_check=True,
                )
                self.assertIsNotNone(candidate)
                assert candidate is not None
                self.assertEqual(candidate["status"], "proved")
                self.assertEqual(candidate["adapter_kind"], expected_kind)
                self.assertEqual(
                    candidate["added_source_guard"]["uop"],
                    "_CHECK_RECURSION_REMAINING",
                )
                self.assertEqual(
                    candidate["evidence"]["claim_kind"],
                    "guard-strengthening-refinement",
                )
                repair_mutations = _build_guard_repair_mutations(
                    plan=plan,
                    strengthening=candidate,
                    project_root=self.project_root,
                    artifact_root=Path(tmp),
                    kernel_check=True,
                    shared_guard_consumers=shared_consumers,
                )
                by_kind = {
                    mutation["mutation_kind"]: mutation
                    for mutation in repair_mutations
                }
                self.assertEqual(
                    by_kind["added-guard-deletion"]["status"],
                    "guard-necessary",
                )
                relaxed = by_kind["recursion-threshold-relaxation"]
                self.assertEqual(relaxed["status"], "safe-relaxation")
                self.assertEqual(
                    relaxed["mutated_source_guard"]["success_predicate"],
                    "0 < py_recursion_remaining",
                )
                self.assertEqual(
                    relaxed["mutated_source_guard"]["uop"],
                    "_CHECK_RECURSION_REMAINING_RELAXED",
                )
                realization = relaxed["source_realization"]
                self.assertEqual(
                    realization["recommended_patch_scope"],
                    "rule-local-new-guard-variant",
                )
                self.assertEqual(
                    realization["shared_helper_consumer_count"], 6
                )
                self.assertFalse(
                    realization["global_shared_helper_change_proved"]
                )
                self.assertEqual(
                    relaxed["source_domain_extension"],
                    "nonempty-kernel-witness",
                )
                self.assertTrue(
                    relaxed["evidence"]["domain_extension_theorem"].endswith(
                        ".relaxation_strictly_extends_repaired_guard"
                    )
                )
                recommendations = (
                    _guard_repair_safe_generalization_recommendations(
                        repair_mutations
                    )
                )
                self.assertEqual(len(recommendations), 1)
                self.assertEqual(
                    recommendations[0]["maximal_proven_relaxations"][0][
                        "mutation_kind"
                    ],
                    "recursion-threshold-relaxation",
                )

        heldout_plan_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daCounterEffectInventory.json"
        )
        heldout_plans = {
            plan["opcode"]: plan
            for plan in json.loads(heldout_plan_path.read_text())["plans"]
        }
        self.assertEqual(
            _guard_strengthening_kind(heldout_plans["CALL_KW_BOUND_METHOD"]),
            "call-kw-bound-method-recursion-guard-strengthening",
        )

    def test_shared_recursion_threshold_is_classified_per_transfer_depth(
        self,
    ) -> None:
        heldout = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daCounterEffectInventory.json"
        )
        cases = (
            (
                self.inventory,
                6,
                {"safe-relaxation": 5, "guard-necessary": 1},
                "refuted",
                "rule-local-new-guard-variant",
            ),
            (
                heldout,
                5,
                {"safe-relaxation": 5},
                "proved",
                "global-shared-helper-threshold-change",
            ),
        )
        with tempfile.TemporaryDirectory(
            prefix="recursion-threshold-test-"
        ) as tmp:
            artifact_root = Path(tmp)
            for (
                input_report,
                expected_count,
                expected_statuses,
                expected_global_status,
                expected_scope,
            ) in cases:
                payload = json.loads(input_report.read_text())
                plans = {plan["opcode"]: plan for plan in payload["plans"]}
                open_report = build_guard_analysis_report(
                    input_report,
                    project_root=self.project_root,
                    artifact_root=artifact_root,
                    kernel_check=False,
                )
                threshold_candidates = [
                    mutation
                    for mutation in open_report["mutations"]
                    if mutation["mutation_kind"]
                    == "recursion-threshold-relaxation"
                ]
                self.assertEqual(len(threshold_candidates), expected_count)
                concluded = []
                for candidate in threshold_candidates:
                    plan = plans[candidate["opcode"]]
                    mutation = _build_mutation(
                        plan=plan,
                        conjunct=candidate["conjunct"],
                        project_root=self.project_root,
                        artifact_root=artifact_root,
                        kernel_check=True,
                        runtime_python=None,
                        original_guard_status="guard-sufficient",
                        mutation_kind=candidate["mutation_kind"],
                        mutated_predicate=candidate["mutated_predicate"],
                    )
                    self.assertIsNotNone(mutation["evidence"])
                    contract = mutation["evidence"]["source_contract"]
                    self.assertEqual(
                        contract["derivation_method"],
                        "extracted-macro-parts+extracted-uop-counter-accesses",
                    )
                    self.assertEqual(
                        contract["positive_binding_schema_version"],
                        3,
                    )
                    self.assertEqual(
                        [
                            effect["uop"]
                            for effect in contract["matched_transfer_effects"]
                        ],
                        (["_CREATE_INIT_FRAME", "_PUSH_FRAME"]
                         if mutation["opcode"] == "CALL_ALLOC_AND_ENTER_INIT"
                         else ["_PUSH_FRAME"]),
                    )
                    for effect in contract["matched_transfer_effects"]:
                        self.assertEqual(
                            effect["access_kind"], "postfix-decrement"
                        )
                        self.assertEqual(effect["delta"], -1)
                        self.assertEqual(effect["condition"], "")
                        self.assertEqual(
                            len(effect["uop_body_sha256"]), 64
                        )
                        self.assertEqual(
                            len(effect["statement_sha256"]), 64
                        )
                        self.assertTrue(
                            set(effect["uop_body_sha256"])
                            <= set("0123456789abcdef")
                        )
                        self.assertTrue(
                            set(effect["statement_sha256"])
                            <= set("0123456789abcdef")
                        )
                    if mutation["opcode"] == "CALL_ALLOC_AND_ENTER_INIT":
                        self.assertEqual(mutation["status"], "guard-necessary")
                        self.assertEqual(
                            contract["required_frame_transfers"], 2
                        )
                        self.assertIsNone(
                            mutation["evidence"].get(
                                "domain_extension_theorem"
                            )
                        )
                    else:
                        self.assertEqual(mutation["status"], "safe-relaxation")
                        self.assertEqual(
                            contract["required_frame_transfers"], 1
                        )
                        self.assertTrue(
                            mutation["evidence"][
                                "domain_extension_theorem"
                            ].endswith(
                                ".relaxation_strictly_extends_original_guard"
                            )
                        )
                    concluded.append(mutation)
                self.assertEqual(
                    dict(sorted(Counter(
                        mutation["status"] for mutation in concluded
                    ).items())),
                    expected_statuses,
                )
                aggregate = _shared_recursion_threshold_analysis(
                    plans.values(), concluded
                )
                self.assertTrue(aggregate["coverage_complete"])
                self.assertEqual(
                    aggregate["global_shared_helper_change_status"],
                    expected_global_status,
                )
                self.assertEqual(
                    aggregate["recommended_patch_scope"], expected_scope
                )

    def test_recursion_threshold_adapter_fails_closed_on_macro_tampering(
        self,
    ) -> None:
        payload = json.loads(self.inventory.read_text())
        plans = {plan["opcode"]: plan for plan in payload["plans"]}
        with tempfile.TemporaryDirectory(
            prefix="recursion-threshold-tamper-"
        ) as tmp:
            artifact_root = Path(tmp)
            report = build_guard_analysis_report(
                self.inventory,
                project_root=self.project_root,
                artifact_root=artifact_root,
                kernel_check=False,
            )
            candidates = {
                mutation["opcode"]: mutation
                for mutation in report["mutations"]
                if mutation["mutation_kind"]
                == "recursion-threshold-relaxation"
            }

            direct = plans["CALL_PY_EXACT_ARGS"]
            direct_candidate = candidates["CALL_PY_EXACT_ARGS"]
            self.assertIsNotNone(
                _adapter_kind(
                    direct,
                    direct_candidate["conjunct"],
                    direct_candidate["mutation_kind"],
                )
            )
            alloc = plans["CALL_ALLOC_AND_ENTER_INIT"]
            alloc_candidate = candidates["CALL_ALLOC_AND_ENTER_INIT"]

            tampered_plans = []
            missing_push = deepcopy(direct)
            missing_push["positive_proof_binding"]["macro_parts"] = [
                part
                for part in missing_push["positive_proof_binding"][
                    "macro_parts"
                ]
                if part != "_PUSH_FRAME"
            ]
            tampered_plans.append((missing_push, direct_candidate))

            duplicate_push = deepcopy(direct)
            duplicate_push["positive_proof_binding"]["macro_parts"].append(
                "_PUSH_FRAME"
            )
            tampered_plans.append((duplicate_push, direct_candidate))

            unexpected_init = deepcopy(direct)
            unexpected_init["positive_proof_binding"]["macro_parts"].append(
                "_CREATE_INIT_FRAME"
            )
            tampered_plans.append((unexpected_init, direct_candidate))

            missing_init = deepcopy(alloc)
            missing_init["positive_proof_binding"]["macro_parts"] = [
                part
                for part in missing_init["positive_proof_binding"][
                    "macro_parts"
                ]
                if part != "_CREATE_INIT_FRAME"
            ]
            tampered_plans.append((missing_init, alloc_candidate))

            missing_push_effect = deepcopy(direct)
            missing_push_effect["positive_proof_binding"][
                "state_counter_access_facts"
            ] = [
                fact
                for fact in missing_push_effect["positive_proof_binding"][
                    "state_counter_access_facts"
                ]
                if fact[0] != "_PUSH_FRAME"
            ]
            tampered_plans.append((missing_push_effect, direct_candidate))

            changed_push_effect = deepcopy(direct)
            for fact in changed_push_effect["positive_proof_binding"][
                "state_counter_access_facts"
            ]:
                if fact[0] == "_PUSH_FRAME":
                    fact[3] = "unsupported-write"
                    fact[4] = 0
            tampered_plans.append((changed_push_effect, direct_candidate))

            conditional_push_effect = deepcopy(direct)
            for fact in conditional_push_effect["positive_proof_binding"][
                "state_counter_access_facts"
            ]:
                if fact[0] == "_PUSH_FRAME":
                    fact[5] = "frame != NULL"
            tampered_plans.append(
                (conditional_push_effect, direct_candidate)
            )

            unexpected_init_effect = deepcopy(direct)
            init_effect = next(
                fact
                for fact in alloc["positive_proof_binding"][
                    "state_counter_access_facts"
                ]
                if fact[0] == "_CREATE_INIT_FRAME"
            )
            unexpected_init_effect["positive_proof_binding"][
                "state_counter_access_facts"
            ].append(deepcopy(init_effect))
            tampered_plans.append((unexpected_init_effect, direct_candidate))

            for tampered, candidate in tampered_plans:
                self.assertIsNone(
                    _adapter_kind(
                        tampered,
                        candidate["conjunct"],
                        candidate["mutation_kind"],
                    )
                )

            failed_closed = _build_mutation(
                plan=missing_push,
                conjunct=direct_candidate["conjunct"],
                project_root=self.project_root,
                artifact_root=artifact_root,
                kernel_check=True,
                runtime_python=None,
                original_guard_status="guard-sufficient",
                mutation_kind=direct_candidate["mutation_kind"],
                mutated_predicate=direct_candidate["mutated_predicate"],
            )
            self.assertEqual(failed_closed["status"], "open-obligation")
            self.assertIsNone(failed_closed["evidence"])

    def test_missing_kernel_attempt_never_becomes_a_guard_conclusion(self) -> None:
        report = self._report()
        selected = [
            mutation
            for mutation in report["mutations"]
            if _adapter_kind(
                next(
                    plan
                    for plan in json.loads(self.inventory.read_text())["plans"]
                    if plan["opcode"] == mutation["opcode"]
                ),
                mutation["conjunct"],
                mutation["mutation_kind"],
            )
            is not None
        ]
        self.assertEqual(len(selected), 270)
        self.assertTrue(
            all(mutation["status"] == "open-obligation" for mutation in selected)
        )
        self.assertTrue(all(mutation["evidence"] is None for mutation in selected))

    def test_structural_families_have_kernel_compilable_adapters(self) -> None:
        report = self._report()
        selected = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"]
            in {
                "BINARY_OP_ADD_INT",
                "BINARY_OP_EXTEND",
                "BINARY_OP_ADD_FLOAT",
                "BINARY_OP_MULTIPLY_INT",
                "BINARY_OP_MULTIPLY_FLOAT",
                "BINARY_OP_SUBTRACT_INT",
                "BINARY_OP_SUBTRACT_FLOAT",
                "BINARY_OP_ADD_UNICODE",
                "BINARY_OP_INPLACE_ADD_UNICODE",
                "BINARY_OP_SUBSCR_DICT",
                "BINARY_OP_SUBSCR_GETITEM",
                "BINARY_OP_SUBSCR_LIST_INT",
                "BINARY_OP_SUBSCR_LIST_SLICE",
                "BINARY_OP_SUBSCR_STR_INT",
                "BINARY_OP_SUBSCR_TUPLE_INT",
                "BINARY_OP_SUBSCR_USTR_INT",
                "COMPARE_OP_FLOAT",
                "COMPARE_OP_INT",
                "COMPARE_OP_STR",
                "CONTAINS_OP_DICT",
                "CONTAINS_OP_SET",
                "TO_BOOL_BOOL",
                "TO_BOOL_ALWAYS_TRUE",
                "TO_BOOL_INT",
                "TO_BOOL_LIST",
                "TO_BOOL_NONE",
                "TO_BOOL_STR",
                "LOAD_ATTR_CLASS",
                "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
                "LOAD_ATTR_INSTANCE_VALUE",
                "LOAD_ATTR_MODULE",
                "LOAD_ATTR_METHOD_LAZY_DICT",
                "LOAD_ATTR_METHOD_NO_DICT",
                "LOAD_ATTR_METHOD_WITH_VALUES",
                "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
                "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
                "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
                "LOAD_ATTR_PROPERTY",
                "LOAD_ATTR_SLOT",
                "LOAD_ATTR_WITH_HINT",
                "LOAD_GLOBAL_BUILTIN",
                "LOAD_GLOBAL_MODULE",
                "GET_ITER_SELF",
                "GET_ITER_VIRTUAL",
                "FOR_ITER_LIST",
                "FOR_ITER_TUPLE",
                "FOR_ITER_RANGE",
                "FOR_ITER_VIRTUAL",
                "FOR_ITER_GEN",
                "SEND_VIRTUAL",
                "SEND_GEN",
                "SEND_ASYNC_GEN",
                "LOAD_SUPER_ATTR_ATTR",
                "LOAD_SUPER_ATTR_METHOD",
                "STORE_ATTR_INSTANCE_VALUE",
                "STORE_ATTR_SLOT",
                "STORE_ATTR_WITH_HINT",
                "CALL_BOUND_METHOD_EXACT_ARGS",
                "CALL_BOUND_METHOD_GENERAL",
                "CALL_ALLOC_AND_ENTER_INIT",
                "CALL_BUILTIN_O",
                "CALL_BUILTIN_FAST",
                "CALL_BUILTIN_FAST_WITH_KEYWORDS",
                "CALL_BUILTIN_CLASS",
                "CALL_ISINSTANCE",
                "CALL_LIST_APPEND",
                "CALL_LEN",
                "CALL_METHOD_DESCRIPTOR_FAST",
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "CALL_METHOD_DESCRIPTOR_NOARGS",
                "CALL_METHOD_DESCRIPTOR_O",
                "CALL_EX_NON_PY_GENERAL",
                "CALL_KW_PY",
                "CALL_KW_NON_PY",
                "CALL_NON_PY_GENERAL",
                "CALL_PY_EXACT_ARGS",
                "CALL_PY_GENERAL",
                "CALL_STR_1",
                "CALL_TUPLE_1",
                "CALL_TYPE_1",
                "UNPACK_SEQUENCE_LIST",
                "UNPACK_SEQUENCE_TUPLE",
                "UNPACK_SEQUENCE_TWO_TUPLE",
                "RESUME_CHECK",
                "RESUME_CHECK_JIT",
                "STORE_SUBSCR_DICT",
                "STORE_SUBSCR_LIST_INT",
            }
            and (
                mutation["conjunct"]["uop"]
                in {
                    "_GUARD_TOS_INT",
                    "_GUARD_NOS_INT",
                    "_GUARD_TOS_FLOAT",
                    "_GUARD_NOS_FLOAT",
                    "_GUARD_TOS_UNICODE",
                    "_GUARD_NOS_UNICODE",
                    "_GUARD_TOS_ANY_DICT",
                    "_GUARD_TOS_ANY_SET",
                    "_TO_BOOL_BOOL",
                    "_TO_BOOL_NONE",
                    "_GUARD_TOS_LIST",
                    "_GUARD_NOS_LIST",
                    "_GUARD_NOS_TUPLE",
                    "_GUARD_NOS_COMPACT_ASCII",
                    "_GUARD_NOS_DICT_SUBSCRIPT",
                    "_BINARY_OP_SUBSCR_CHECK_FUNC",
                    "_GUARD_BINARY_OP_EXTEND",
                    "_GUARD_TOS_SLICE",
                    "_BINARY_OP_SUBSCR_LIST_INT",
                    "_BINARY_OP_SUBSCR_STR_INT",
                    "_GUARD_BINARY_OP_SUBSCR_TUPLE_INT_BOUNDS",
                    "_BINARY_OP_SUBSCR_USTR_INT",
                    "_GUARD_TYPE_VERSION",
                    "_CHECK_ATTR_CLASS",
                    "_CHECK_MANAGED_OBJECT_HAS_VALUES",
                    "_LOAD_ATTR_INSTANCE_VALUE",
                    "_LOAD_ATTR_MODULE",
                    "_GUARD_DORV_VALUES_INST_ATTR_FROM_DICT",
                    "_GUARD_KEYS_VERSION",
                    "_CHECK_ATTR_METHOD_LAZY_DICT",
                    "_CHECK_PEP_523",
                    "_LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN_FRAME",
                    "_LOAD_ATTR_PROPERTY_FRAME",
                    "_LOAD_ATTR_SLOT",
                    "_LOAD_ATTR_WITH_HINT",
                    "_GUARD_GLOBALS_VERSION",
                    "_LOAD_GLOBAL_BUILTINS",
                    "_LOAD_GLOBAL_MODULE",
                    "_GUARD_ITERATOR",
                    "_GUARD_ITER_VIRTUAL",
                    "_ITER_CHECK_LIST",
                    "_ITER_CHECK_TUPLE",
                    "_ITER_CHECK_RANGE",
                    "_GUARD_TOS_NOT_NULL",
                    "_FOR_ITER_GEN_FRAME",
                    "_GUARD_TOS_IS_NONE",
                    "_GUARD_NOS_NOT_NULL",
                    "_SEND_GEN_FRAME",
                    "_GUARD_3OS_ASYNC_GEN_ASEND",
                    "_LOAD_SUPER_ATTR_ATTR",
                    "_GUARD_LOAD_SUPER_ATTR_METHOD",
                    "_GUARD_TYPE_VERSION_LOCKED",
                    "_GUARD_DORV_NO_DICT",
                    "_STORE_ATTR_WITH_HINT",
                    "_CHECK_RECURSION_REMAINING",
                    "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS",
                    "_CHECK_FUNCTION_VERSION",
                    "_CHECK_FUNCTION_VERSION_KW",
                    "_CHECK_METHOD_VERSION",
                    "_CHECK_FUNCTION_EXACT_ARGS",
                    "_CHECK_STACK_SPACE",
                    "_GUARD_CALLABLE_BUILTIN_CLASS",
                    "_GUARD_THIRD_NULL",
                    "_GUARD_CALLABLE_ISINSTANCE",
                    "_GUARD_CALLABLE_LIST_APPEND",
                    "_GUARD_NOS_NULL",
                    "_GUARD_CALLABLE_STR_1",
                    "_GUARD_CALLABLE_TUPLE_1",
                    "_GUARD_CALLABLE_TYPE_1",
                    "_GUARD_CALLABLE_BUILTIN_O",
                    "_GUARD_CALLABLE_BUILTIN_FAST",
                    "_GUARD_CALLABLE_BUILTIN_FAST_WITH_KEYWORDS",
                    "_GUARD_CALLABLE_LEN",
                    "_CHECK_OBJECT",
                    "_ALLOCATE_OBJECT",
                    "_GUARD_NOS_NOT_NULL",
                    "_CALL_LIST_APPEND",
                    "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
                    "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                    "_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS",
                    "_GUARD_CALLABLE_METHOD_DESCRIPTOR_O",
                    "_CHECK_RECURSION_LIMIT",
                    "_CHECK_IS_NOT_PY_CALLABLE",
                    "_CHECK_IS_NOT_PY_CALLABLE_KW",
                    "_CHECK_IS_NOT_PY_CALLABLE_EX",
                    "_GUARD_TOS_LIST",
                    "_GUARD_TOS_TUPLE",
                    "_UNPACK_SEQUENCE_LIST",
                    "_UNPACK_SEQUENCE_TUPLE",
                    "_UNPACK_SEQUENCE_TWO_TUPLE",
                    "_RESUME_CHECK",
                    "_GUARD_NOS_DICT_STORE_SUBSCRIPT",
                    "_STORE_SUBSCR_LIST_INT",
                }
            )
        ]
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        compiled_kinds: set[str] = set()
        with tempfile.TemporaryDirectory(prefix="guard-adapter-test-") as tmp:
            root = Path(tmp)
            for mutation in selected:
                kind = _adapter_kind(
                    plans[mutation["opcode"]],
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                if kind is None:
                    continue
                with self.subTest(
                    adapter_kind=kind,
                    mutation_id=mutation["mutation_id"],
                ):
                    compiled = _compile_adapter(
                        project_root=self.project_root,
                        artifact_root=root,
                        mutation_id=mutation["mutation_id"],
                        adapter_kind=kind,
                    )
                    self.assertEqual(
                        compiled["kernel_status"],
                        "passed",
                        compiled.get("kernel_stdout", "")
                        + compiled.get("kernel_stderr", ""),
                    )
                    compiled_kinds.add(kind)
        self.assertEqual(
            compiled_kinds,
            {
                "add-int-left-subclass-refutation",
                "binary-extend-descriptor-match-refutation",
                "add-int-right-subclass-refutation",
                "add-int-left-unbounded-subclass-refutation",
                "add-int-right-unbounded-subclass-refutation",
                "multiply-int-left-subclass-refutation",
                "multiply-int-right-subclass-refutation",
                "multiply-int-left-unbounded-subclass-refutation",
                "multiply-int-right-unbounded-subclass-refutation",
                "subtract-int-left-subclass-refutation",
                "subtract-int-right-subclass-refutation",
                "subtract-int-left-unbounded-subclass-refutation",
                "subtract-int-right-unbounded-subclass-refutation",
                "add-int-left-noncompact-refutation",
                "add-int-right-noncompact-refutation",
                "multiply-int-left-noncompact-refutation",
                "multiply-int-right-noncompact-refutation",
                "subtract-int-left-noncompact-refutation",
                "subtract-int-right-noncompact-refutation",
                "add-float-left-subclass-refutation",
                "add-float-right-subclass-refutation",
                "multiply-float-left-subclass-refutation",
                "multiply-float-right-subclass-refutation",
                "subtract-float-left-subclass-refutation",
                "subtract-float-right-subclass-refutation",
                "compare-float-left-subclass-refutation",
                "compare-float-right-subclass-refutation",
                "compare-int-left-subclass-refutation",
                "compare-int-right-subclass-refutation",
                "compare-int-left-unbounded-subclass-refutation",
                "compare-int-right-unbounded-subclass-refutation",
                "compare-int-left-noncompact-refutation",
                "compare-int-right-noncompact-refutation",
                "compare-string-left-subclass-refutation",
                "compare-string-right-subclass-refutation",
                "contains-dict-subclass-refutation",
                "contains-set-subclass-refutation",
                "unicode-add-plain-left-subclass-refutation",
                "unicode-add-plain-right-subclass-refutation",
                "unicode-add-inplace-left-subclass-refutation",
                "unicode-add-inplace-right-subclass-refutation",
                "subscript-list-int-container-subclass-refutation",
                "subscript-list-int-bounds-refutation",
                "subscript-list-int-index-noncompact-exact-refutation",
                "subscript-list-int-index-noncompact-unbounded-refutation",
                "subscript-list-int-index-subclass-safe-relaxation",
                "subscript-list-slice-container-subclass-refutation",
                "subscript-list-slice-input-type-refutation",
                "subscript-dict-mapping-function-refutation",
                "subscript-dict-mapping-presence-refutation",
                "subscript-str-int-ascii-layout-refutation",
                "subscript-str-int-bounds-refutation",
                "subscript-str-int-container-subclass-refutation",
                "subscript-str-int-index-noncompact-exact-refutation",
                "subscript-str-int-index-noncompact-unbounded-refutation",
                "subscript-str-int-index-subclass-safe-relaxation",
                "subscript-str-int-negative-index-refutation",
                "subscript-tuple-int-bounds-refutation",
                "subscript-tuple-int-container-subclass-refutation",
                "subscript-tuple-int-index-noncompact-exact-refutation",
                "subscript-tuple-int-index-noncompact-unbounded-refutation",
                "subscript-tuple-int-index-subclass-safe-relaxation",
                "subscript-tuple-int-negative-index-refutation",
                "subscript-ustr-int-ascii-singleton-bounds-refutation",
                "subscript-ustr-int-bounds-refutation",
                "subscript-ustr-int-container-subclass-refutation",
                "subscript-ustr-int-index-noncompact-exact-refutation",
                "subscript-ustr-int-index-noncompact-unbounded-refutation",
                "subscript-ustr-int-index-subclass-safe-relaxation",
                "subscript-ustr-int-negative-index-refutation",
                "to-bool-bool-singleton-refutation",
                "to-bool-none-singleton-refutation",
                "to-bool-int-subclass-refutation",
                "to-bool-int-unbounded-subclass-refutation",
                "to-bool-int-noncompact-safe-relaxation",
                "to-bool-list-subclass-refutation",
                "to-bool-string-subclass-refutation",
                "to-bool-always-true-version-refutation",
                "load-attr-metaclass-version-refutation",
                "load-attr-class-version-immutable-refutation",
                "load-attr-class-owner-type-refutation",
                "load-attr-class-version-versioned-metaclass-refutation",
                "load-attr-module-routing-refutation",
                "load-attr-module-keys-version-refutation",
                "load-attr-module-nonnull-refutation",
                "load-attr-with-hint-version-refutation",
                "load-attr-with-hint-dict-null-refutation",
                "load-attr-with-hint-bounds-refutation",
                "load-attr-with-hint-unicode-kind-refutation",
                "load-attr-with-hint-key-identity-refutation",
                "load-attr-with-hint-nonnull-refutation",
                "load-attr-method-lazy-dict-type-version-refutation",
                "load-attr-method-lazy-dict-dict-absence-refutation",
                "load-attr-method-no-dict-type-version-refutation",
                "load-attr-method-with-values-type-version-refutation",
                "load-attr-method-with-values-inline-valid-refutation",
                "load-attr-method-with-values-keys-version-refutation",
                "load-attr-nondescriptor-no-dict-type-version-refutation",
                "load-attr-nondescriptor-with-values-type-version-refutation",
                "load-attr-nondescriptor-with-values-inline-valid-refutation",
                "load-attr-nondescriptor-with-values-keys-version-refutation",
                "load-attr-getattribute-type-version-refutation",
                "load-attr-getattribute-stack-space-refutation",
                "load-attr-getattribute-pep523-refutation",
                "load-attr-getattribute-function-version-refutation",
                "load-attr-property-type-version-refutation",
                "load-attr-property-stack-space-refutation",
                "load-attr-property-pep523-refutation",
                "load-attr-property-function-version-refutation",
                "load-attr-instance-version-refutation",
                "load-attr-instance-inline-valid-refutation",
                "load-attr-instance-nonnull-refutation",
                "load-attr-slot-version-refutation",
                "load-attr-slot-nonnull-refutation",
                "load-global-module-globals-version-refutation",
                "load-global-module-globals-exactness-refutation",
                "load-global-builtin-globals-exactness-refutation",
                "load-global-builtin-builtins-exactness-refutation",
                "load-global-builtin-globals-version-refutation",
                "load-global-builtin-builtins-version-refutation",
                "load-global-module-nonnull-refutation",
                "load-global-builtin-nonnull-refutation",
                "get-iter-self-slot-refutation",
                "get-iter-virtual-slot-refutation",
                "for-iter-list-subclass-marker-refutation",
                "for-iter-tuple-subclass-marker-refutation",
                "for-iter-range-final-type-guard-equivalence",
                "for-iter-virtual-marker-refutation",
                "for-iter-gen-final-type-guard-equivalence",
                "for-iter-gen-pep523-refutation",
                "for-iter-gen-executing-refutation",
                "send-virtual-none-value-refutation",
                "send-virtual-marker-refutation",
                "send-gen-executing-refutation",
                "send-gen-pep523-refutation",
                "send-gen-final-types-guard-equivalence",
                "send-async-gen-final-type-guard-equivalence",
                "load-super-attr-plain-global-refutation",
                "load-super-attr-plain-class-refutation",
                "load-super-attr-method-global-refutation",
                "load-super-attr-method-class-refutation",
                "store-attr-managed-inline-version-refutation",
                "store-attr-managed-inline-layout-refutation",
                "store-attr-object-slot-version-refutation",
                "store-attr-dict-hint-version-refutation",
                "store-attr-dict-hint-dict-refutation",
                "store-attr-dict-hint-layout-refutation",
                "store-attr-dict-hint-key-identity-refutation",
                "store-attr-dict-hint-nonnull-refutation",
                "call-one-arg-str-self-null-refutation",
                "call-one-arg-str-callable-identity-refutation",
                "call-one-arg-tuple-self-null-refutation",
                "call-one-arg-tuple-callable-identity-refutation",
                "call-one-arg-type-self-null-refutation",
                "call-one-arg-type-callable-identity-refutation",
                "call-fixed-builtin-o-meth-o-guard-equivalence",
                "call-fixed-builtin-o-convention-refutation",
                "call-fixed-builtin-o-arity-refutation",
                "call-fixed-builtin-o-recursion-refutation",
                "call-fixed-len-self-null-refutation",
                "call-fixed-len-callable-identity-refutation",
                "call-builtin-fast-exactness-guard-equivalence",
                "call-builtin-fast-convention-refutation",
                "call-builtin-fast-keywords-exactness-guard-equivalence",
                "call-builtin-fast-keywords-convention-refutation",
                "call-keyword-non-python-python-function-safe-relaxation",
                "call-keyword-non-python-bound-method-safe-relaxation",
                "call-non-python-general-python-function-safe-relaxation",
                "call-non-python-general-bound-method-safe-relaxation",
                "call-extended-non-python-python-function-safe-relaxation",
                "call-keyword-frame-pep523-refutation",
                "call-keyword-frame-callable-shape-refutation",
                "call-keyword-frame-function-version-refutation",
                "call-keyword-frame-recursion-refutation",
                "call-keyword-frame-recursion-threshold-safe-relaxation",
                "call-alloc-init-direct-pep523-refutation",
                "call-alloc-init-direct-self-null-refutation",
                "call-alloc-init-direct-callable-type-refutation",
                "call-alloc-init-direct-type-version-refutation",
                "call-alloc-init-direct-recursion-refutation",
                "call-alloc-init-direct-recursion-threshold-refutation",
                "call-alloc-init-direct-stack-space-refutation",
                "call-frame-direct-exact-pep523-refutation",
                "call-frame-direct-exact-callable-shape-refutation",
                "call-frame-direct-exact-function-version-refutation",
                "call-frame-direct-exact-arity-refutation",
                "call-frame-direct-exact-stack-space-refutation",
                "call-frame-direct-exact-recursion-refutation",
                "call-frame-direct-exact-recursion-threshold-safe-relaxation",
                "call-frame-bound-exact-pep523-refutation",
                "call-frame-bound-exact-self-null-refutation",
                "call-frame-bound-exact-method-shape-refutation",
                "call-frame-bound-exact-method-function-shape-refutation",
                "call-frame-bound-exact-function-version-refutation",
                "call-frame-bound-exact-arity-refutation",
                "call-frame-bound-exact-stack-space-refutation",
                "call-frame-bound-exact-recursion-refutation",
                "call-frame-bound-exact-recursion-threshold-safe-relaxation",
                "call-frame-direct-general-pep523-refutation",
                "call-frame-direct-general-callable-shape-refutation",
                "call-frame-direct-general-function-version-refutation",
                "call-frame-direct-general-recursion-refutation",
                "call-frame-direct-general-recursion-threshold-safe-relaxation",
                "call-frame-bound-general-pep523-refutation",
                "call-frame-bound-general-self-null-refutation",
                "call-frame-bound-general-method-shape-refutation",
                "call-frame-bound-general-method-function-shape-refutation",
                "call-frame-bound-general-function-version-refutation",
                "call-frame-bound-general-recursion-refutation",
                "call-frame-bound-general-recursion-threshold-safe-relaxation",
                "call-method-descriptor-descriptor-fastcall-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-fastcall-convention-refutation",
                "call-method-descriptor-descriptor-fastcall-arity-refutation",
                "call-method-descriptor-descriptor-fastcall-receiver-subtype-safe-relaxation",
                "call-method-descriptor-descriptor-fastcall-keywords-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-fastcall-keywords-convention-refutation",
                "call-method-descriptor-descriptor-fastcall-keywords-arity-refutation",
                "call-method-descriptor-descriptor-fastcall-keywords-receiver-subtype-safe-relaxation",
                "call-method-descriptor-descriptor-noargs-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-noargs-convention-refutation",
                "call-method-descriptor-descriptor-noargs-arity-refutation",
                "call-method-descriptor-descriptor-noargs-receiver-subtype-safe-relaxation",
                "call-method-descriptor-descriptor-noargs-recursion-refutation",
                "call-method-descriptor-descriptor-one-arg-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-one-arg-convention-refutation",
                "call-method-descriptor-descriptor-one-arg-arity-refutation",
                "call-method-descriptor-descriptor-one-arg-receiver-subtype-safe-relaxation",
                "call-method-descriptor-descriptor-one-arg-recursion-refutation",
                "call-purpose-observable-builtin-class-callable-type-refutation",
                "call-purpose-observable-builtin-class-vectorcall-refutation",
                "call-purpose-observable-isinstance-call-layout-refutation",
                "call-purpose-observable-isinstance-callable-identity-refutation",
                "call-purpose-observable-list-append-callable-identity-refutation",
                "call-purpose-observable-list-append-self-presence-refutation",
                "call-purpose-observable-list-append-receiver-subtype-safe-relaxation",
                "unpack-list-dynamic-exactness-refutation",
                "unpack-list-dynamic-arity-refutation",
                "unpack-tuple-dynamic-exactness-refutation",
                "unpack-tuple-dynamic-arity-refutation",
                "unpack-tuple-two-exactness-refutation",
                "unpack-tuple-two-arity-refutation",
                "resume-check-eval-breaker-refutation",
                "profile-resume-check-signal-clock-refutation",
                "profile-resume-check-tlbc-index-refutation",
                "profile-call-list-append-lock-guard-equivalence",
                "profile-for-iter-range-unique-safe-relaxation",
                "profile-store-attr-hint-lock-guard-equivalence",
                "profile-store-subscr-list-lock-guard-equivalence",
                "profile-subscript-list-result-safe-relaxation",
                "profile-unpack-list-lock-guard-equivalence",
                "store-subscr-list-index-subclass-safe-relaxation",
                "store-subscr-dict-mapping-presence-refutation",
                "store-subscr-dict-mapping-function-refutation",
                "store-subscr-list-index-noncompact-exact-refutation",
                "store-subscr-list-index-noncompact-unbounded-refutation",
                "store-subscr-list-container-subclass-refutation",
                "store-subscr-list-bounds-refutation",
                "subscript-getitem-pep523-refutation",
                "subscript-getitem-heap-type-refutation",
                "subscript-getitem-cached-null-refutation",
                "subscript-getitem-function-version-refutation",
                "subscript-getitem-stack-space-refutation",
            },
        )

    def test_binary_extend_adapter_routing_uses_structural_bindings(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        renamed_plan = deepcopy(plans["BINARY_OP_EXTEND"])
        renamed_plan["opcode"] = "RENAMED_BINARY_DESCRIPTOR_ACTION"
        renamed_plan["template_id"] = "binary.new-descriptor-dialect.v2"
        mutation = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "BINARY_OP_EXTEND"
        )
        renamed_conjunct = deepcopy(mutation["conjunct"])
        renamed_conjunct["predicate"] = "! renamed_guard_result"
        self.assertEqual(
            _adapter_kind(
                renamed_plan,
                renamed_conjunct,
                mutation["mutation_kind"],
            ),
            "binary-extend-descriptor-match-refutation",
        )

    def test_call_frame_adapter_routing_uses_structural_bindings(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_PY_EXACT_ARGS": {
                "call-frame-direct-exact-pep523-refutation",
                "call-frame-direct-exact-callable-shape-refutation",
                "call-frame-direct-exact-function-version-refutation",
                "call-frame-direct-exact-arity-refutation",
                "call-frame-direct-exact-stack-space-refutation",
                "call-frame-direct-exact-recursion-refutation",
                "call-frame-direct-exact-recursion-threshold-safe-relaxation",
            },
            "CALL_BOUND_METHOD_EXACT_ARGS": {
                "call-frame-bound-exact-pep523-refutation",
                "call-frame-bound-exact-self-null-refutation",
                "call-frame-bound-exact-method-shape-refutation",
                "call-frame-bound-exact-method-function-shape-refutation",
                "call-frame-bound-exact-function-version-refutation",
                "call-frame-bound-exact-arity-refutation",
                "call-frame-bound-exact-stack-space-refutation",
                "call-frame-bound-exact-recursion-refutation",
                "call-frame-bound-exact-recursion-threshold-safe-relaxation",
            },
            "CALL_PY_GENERAL": {
                "call-frame-direct-general-pep523-refutation",
                "call-frame-direct-general-callable-shape-refutation",
                "call-frame-direct-general-function-version-refutation",
                "call-frame-direct-general-recursion-refutation",
                "call-frame-direct-general-recursion-threshold-safe-relaxation",
            },
            "CALL_BOUND_METHOD_GENERAL": {
                "call-frame-bound-general-pep523-refutation",
                "call-frame-bound-general-self-null-refutation",
                "call-frame-bound-general-method-shape-refutation",
                "call-frame-bound-general-method-function-shape-refutation",
                "call-frame-bound-general-function-version-refutation",
                "call-frame-bound-general-recursion-refutation",
                "call-frame-bound-general-recursion-threshold-safe-relaxation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "call.new-frame-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        heldout_plan_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daCounterEffectInventory.json"
        )
        heldout_guard_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daGuardAdequacyMinimality.json"
        )
        heldout_plans = {
            plan["opcode"]: plan
            for plan in json.loads(heldout_plan_path.read_text())["plans"]
        }
        heldout_mutations = json.loads(heldout_guard_path.read_text())[
            "mutations"
        ]
        for opcode, expected_kinds in expected.items():
            actual = {
                kind
                for mutation in heldout_mutations
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        heldout_plans[opcode],
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

            unsupported = deepcopy(heldout_plans[opcode])
            unsupported["template_bindings"] = [
                (
                    key,
                    "unknown-frame-transfer"
                    if key == "execution_protocol"
                    else value,
                )
                for key, value in unsupported["template_bindings"]
            ]
            self.assertTrue(
                all(
                    _adapter_kind(
                        unsupported,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                    is None
                    for mutation in heldout_mutations
                    if mutation["opcode"] == opcode
                )
            )

    def test_one_arg_builtin_adapter_routing_uses_structural_bindings(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_STR_1": {
                "call-one-arg-str-self-null-refutation",
                "call-one-arg-str-callable-identity-refutation",
            },
            "CALL_TUPLE_1": {
                "call-one-arg-tuple-self-null-refutation",
                "call-one-arg-tuple-callable-identity-refutation",
            },
            "CALL_TYPE_1": {
                "call-one-arg-type-self-null-refutation",
                "call-one-arg-type-callable-identity-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "call.new-one-arg-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

    def test_fixed_purpose_one_arg_adapter_routing_uses_structural_bindings(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_BUILTIN_O": {
                "call-fixed-builtin-o-meth-o-guard-equivalence",
                "call-fixed-builtin-o-convention-refutation",
                "call-fixed-builtin-o-arity-refutation",
                "call-fixed-builtin-o-recursion-refutation",
            },
            "CALL_LEN": {
                "call-fixed-len-self-null-refutation",
                "call-fixed-len-callable-identity-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "call.new-fixed-one-arg-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        exactness = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_BUILTIN_O"
            and mutation["mutation_kind"] == "exact-type-to-subclass"
        )
        unknown_revision = deepcopy(plans["CALL_BUILTIN_O"])
        unknown_revision["source_commit"] = "0" * 40
        self.assertIsNone(
            _adapter_kind(
                unknown_revision,
                exactness["conjunct"],
                exactness["mutation_kind"],
            )
        )

    def test_alloc_init_adapter_routing_uses_protocol_bindings(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        plan = deepcopy(plans["CALL_ALLOC_AND_ENTER_INIT"])
        plan["opcode"] = "RENAMED_ALLOC_INIT"
        plan["template_id"] = "call.new-alloc-init-dialect.v2"
        actual = {
            kind
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_ALLOC_AND_ENTER_INIT"
            and (
                kind := _adapter_kind(
                    plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )
            is not None
        }
        self.assertEqual(
            actual,
            {
                "call-alloc-init-direct-pep523-refutation",
                "call-alloc-init-direct-self-null-refutation",
                "call-alloc-init-direct-callable-type-refutation",
                "call-alloc-init-direct-type-version-refutation",
                "call-alloc-init-direct-recursion-refutation",
                "call-alloc-init-direct-recursion-threshold-refutation",
                "call-alloc-init-direct-stack-space-refutation",
            },
        )

        heldout_report_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daGuardAdequacyMinimality.json"
        )
        heldout_input_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython314Branch8ece4daCounterEffectInventory.json"
        )
        heldout_report = json.loads(heldout_report_path.read_text())
        heldout_plan = next(
            plan
            for plan in json.loads(heldout_input_path.read_text())["plans"]
            if plan["opcode"] == "CALL_ALLOC_AND_ENTER_INIT"
        )
        heldout_plan = deepcopy(heldout_plan)
        heldout_plan["opcode"] = "RENAMED_ALLOC_INIT_CONSUMING"
        heldout_plan["template_id"] = "call.new-alloc-init-dialect.v2"
        consuming = {
            kind
            for mutation in heldout_report["mutations"]
            if mutation["opcode"] == "CALL_ALLOC_AND_ENTER_INIT"
            and (
                kind := _adapter_kind(
                    heldout_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )
            is not None
        }
        self.assertEqual(
            consuming,
            {
                "call-alloc-init-consuming-pep523-refutation",
                "call-alloc-init-consuming-self-null-refutation",
                "call-alloc-init-consuming-callable-type-refutation",
                "call-alloc-init-consuming-type-version-refutation",
                "call-alloc-init-consuming-stack-space-refutation",
            },
        )

    def test_builtin_fast_adapter_routing_uses_structural_bindings(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_BUILTIN_FAST": {
                "call-builtin-fast-exactness-guard-equivalence",
                "call-builtin-fast-convention-refutation",
            },
            "CALL_BUILTIN_FAST_WITH_KEYWORDS": {
                "call-builtin-fast-keywords-exactness-guard-equivalence",
                "call-builtin-fast-keywords-convention-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed = deepcopy(plans[opcode])
            renamed["opcode"] = f"RENAMED_{opcode}"
            renamed["template_id"] = "call.new-builtin-fast-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

            exactness = next(
                mutation
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and mutation["mutation_kind"] == "exact-type-to-subclass"
            )
            unknown_revision = deepcopy(renamed)
            unknown_revision["source_commit"] = "0" * 40
            self.assertIsNone(
                _adapter_kind(
                    unknown_revision,
                    exactness["conjunct"],
                    exactness["mutation_kind"],
                )
            )

    def test_non_python_vectorcall_relaxation_routing_is_structural(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_NON_PY_GENERAL": {
                "call-non-python-general-python-function-safe-relaxation",
                "call-non-python-general-bound-method-safe-relaxation",
            },
            "CALL_KW_NON_PY": {
                "call-keyword-non-python-python-function-safe-relaxation",
                "call-keyword-non-python-bound-method-safe-relaxation",
            },
        }
        consuming_protocols = {
            "CALL_NON_PY_GENERAL": (
                "pyobject-vectorcall+stackref-conversion+"
                "consuming-cleanup+periodic-exception"
            ),
            "CALL_KW_NON_PY": (
                "pyobject-keyword-vectorcall+stackref-conversion+"
                "consuming-cleanup+periodic-exception"
            ),
        }
        for opcode, expected_kinds in expected.items():
            renamed = deepcopy(plans[opcode])
            renamed["opcode"] = f"RENAMED_{opcode}"
            renamed["template_id"] = "call.new-vectorcall-dialect.v2"
            renamed["template_bindings"] = [
                (
                    key,
                    consuming_protocols[opcode]
                    if key == "execution_protocol"
                    else value,
                )
                for key, value in renamed["template_bindings"]
            ]
            mutations = [
                mutation
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            ]
            actual = {
                kind
                for mutation in mutations
                if (
                    kind := _adapter_kind(
                        renamed,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

            unknown_revision = deepcopy(renamed)
            unknown_revision["source_commit"] = "0" * 40
            self.assertTrue(
                all(
                    _adapter_kind(
                        unknown_revision,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                    is None
                    for mutation in mutations
                )
            )

    def test_keyword_python_frame_guard_routing_is_structural(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        renamed = deepcopy(plans["CALL_KW_PY"])
        renamed["opcode"] = "RENAMED_KEYWORD_PYTHON_FRAME_CALL"
        renamed["template_id"] = "call.new-keyword-frame-dialect.v2"
        renamed["template_bindings"] = [
            (
                key,
                (
                    "keyword-argument-binding+recursion-guard+"
                    "frame-transfer+implicit-macro-stack-boundary"
                )
                if key == "execution_protocol"
                else value,
            )
            for key, value in renamed["template_bindings"]
        ]
        mutations = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_KW_PY"
        ]
        actual = {
            kind
            for mutation in mutations
            if (
                kind := _adapter_kind(
                    renamed,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )
            is not None
        }
        self.assertEqual(
            actual,
            {
                "call-keyword-frame-pep523-refutation",
                "call-keyword-frame-callable-shape-refutation",
                "call-keyword-frame-function-version-refutation",
                "call-keyword-frame-recursion-refutation",
                "call-keyword-frame-recursion-threshold-safe-relaxation",
            },
        )

        unsupported = deepcopy(renamed)
        unsupported["template_bindings"] = [
            (key, "unknown-frame-transfer" if key == "execution_protocol" else value)
            for key, value in unsupported["template_bindings"]
        ]
        self.assertTrue(
            all(
                _adapter_kind(
                    unsupported,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                is None
                for mutation in mutations
            )
        )

    def test_extended_non_python_call_relaxation_routing_is_structural(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        renamed = deepcopy(plans["CALL_EX_NON_PY_GENERAL"])
        renamed["opcode"] = "RENAMED_EXTENDED_NON_PYTHON_CALL"
        renamed["template_id"] = "call.new-extended-direct-dialect.v2"
        mutation = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_EX_NON_PY_GENERAL"
        )
        self.assertEqual(
            _adapter_kind(
                renamed,
                mutation["conjunct"],
                mutation["mutation_kind"],
            ),
            "call-extended-non-python-python-function-safe-relaxation",
        )

        unknown_revision = deepcopy(renamed)
        unknown_revision["source_commit"] = "0" * 40
        self.assertIsNone(
            _adapter_kind(
                unknown_revision,
                mutation["conjunct"],
                mutation["mutation_kind"],
            )
        )

    def test_method_descriptor_adapter_routing_uses_structural_bindings(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_METHOD_DESCRIPTOR_FAST": {
                "call-method-descriptor-descriptor-fastcall-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-fastcall-convention-refutation",
                "call-method-descriptor-descriptor-fastcall-arity-refutation",
                "call-method-descriptor-descriptor-fastcall-receiver-subtype-safe-relaxation",
            },
            "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": {
                "call-method-descriptor-descriptor-fastcall-keywords-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-fastcall-keywords-convention-refutation",
                "call-method-descriptor-descriptor-fastcall-keywords-arity-refutation",
                "call-method-descriptor-descriptor-fastcall-keywords-receiver-subtype-safe-relaxation",
            },
            "CALL_METHOD_DESCRIPTOR_NOARGS": {
                "call-method-descriptor-descriptor-noargs-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-noargs-convention-refutation",
                "call-method-descriptor-descriptor-noargs-arity-refutation",
                "call-method-descriptor-descriptor-noargs-receiver-subtype-safe-relaxation",
                "call-method-descriptor-descriptor-noargs-recursion-refutation",
            },
            "CALL_METHOD_DESCRIPTOR_O": {
                "call-method-descriptor-descriptor-one-arg-descriptor-shape-refutation",
                "call-method-descriptor-descriptor-one-arg-convention-refutation",
                "call-method-descriptor-descriptor-one-arg-arity-refutation",
                "call-method-descriptor-descriptor-one-arg-receiver-subtype-safe-relaxation",
                "call-method-descriptor-descriptor-one-arg-recursion-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "call.method-descriptor-v2"
            renamed_plan["template_bindings"] = [
                (
                    key,
                    f"{value}-consuming"
                    if key == "call_method_descriptor_variant"
                    else value,
                )
                for key, value in renamed_plan["template_bindings"]
            ]
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

    def test_fixed_purpose_adapter_routing_reuses_consuming_dialect(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CALL_BUILTIN_CLASS": {
                "call-purpose-observable-builtin-class-callable-type-refutation",
                "call-purpose-observable-builtin-class-vectorcall-refutation",
            },
            "CALL_ISINSTANCE": {
                "call-purpose-observable-isinstance-call-layout-refutation",
                "call-purpose-observable-isinstance-callable-identity-refutation",
            },
            "CALL_LIST_APPEND": {
                "call-purpose-observable-list-append-callable-identity-refutation",
                "call-purpose-observable-list-append-self-presence-refutation",
                "call-purpose-observable-list-append-receiver-subtype-safe-relaxation",
                "profile-call-list-append-lock-guard-equivalence",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "call.fixed-purpose-v2"
            renamed_plan["template_bindings"] = [
                (
                    key,
                    f"{value}-consuming"
                    if key == "call_fixed_purpose_variant"
                    else value,
                )
                for key, value in renamed_plan["template_bindings"]
            ]
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        list_plan = deepcopy(plans["CALL_LIST_APPEND"])
        list_plan["opcode"] = "RENAMED_CALL_LIST_APPEND"
        list_plan["template_id"] = "call.fixed-purpose-v2"
        list_plan["template_bindings"] = [
            (
                key,
                "observable-list-append-consuming"
                if key == "call_fixed_purpose_variant"
                else value,
            )
            for key, value in list_plan["template_bindings"]
        ]
        exact_mutation = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_LIST_APPEND"
            and mutation["mutation_kind"] == "exact-type-to-subclass"
        )
        compatible_conjunct = deepcopy(exact_mutation["conjunct"])
        compatible_conjunct["semantic_helper"] = "PyList_Check"
        compatible_conjunct["predicate"] = "! PyList_Check ( self_o )"
        kind = _adapter_kind(
            list_plan, compatible_conjunct, "conjunct-deletion"
        )
        self.assertEqual(
            kind,
            "call-purpose-observable-list-append-receiver-layout-refutation",
        )
        with tempfile.TemporaryDirectory(
            prefix="guard-fixed-purpose-consuming-"
        ) as tmp:
            compiled = _compile_adapter(
                project_root=self.project_root,
                artifact_root=Path(tmp),
                mutation_id=exact_mutation["mutation_id"],
                adapter_kind=kind,
            )
        self.assertEqual(
            compiled["kernel_status"],
            "passed",
            compiled.get("kernel_stdout", "")
            + compiled.get("kernel_stderr", ""),
        )

    def test_load_global_adapter_routing_uses_structural_bindings(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "LOAD_GLOBAL_MODULE": {
                "load-global-module-globals-exactness-refutation",
                "load-global-module-globals-version-refutation",
                "load-global-module-nonnull-refutation",
            },
            "LOAD_GLOBAL_BUILTIN": {
                "load-global-builtin-globals-exactness-refutation",
                "load-global-builtin-builtins-exactness-refutation",
                "load-global-builtin-globals-version-refutation",
                "load-global-builtin-builtins-version-refutation",
                "load-global-builtin-nonnull-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "load-global.new-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

    def test_load_attr_adapter_routing_does_not_depend_on_opcode_name(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "LOAD_ATTR_CLASS": {
                "load-attr-class-owner-type-refutation",
                "load-attr-class-version-immutable-refutation",
            },
            "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": {
                "load-attr-class-owner-type-refutation",
                "load-attr-metaclass-version-refutation",
                "load-attr-class-version-versioned-metaclass-refutation",
            },
            "LOAD_ATTR_MODULE": {
                "load-attr-module-routing-refutation",
                "load-attr-module-keys-version-refutation",
                "load-attr-module-nonnull-refutation",
            },
            "LOAD_ATTR_WITH_HINT": {
                "load-attr-with-hint-version-refutation",
                "load-attr-with-hint-dict-null-refutation",
                "load-attr-with-hint-bounds-refutation",
                "load-attr-with-hint-unicode-kind-refutation",
                "load-attr-with-hint-key-identity-refutation",
                "load-attr-with-hint-nonnull-refutation",
            },
            "LOAD_ATTR_METHOD_LAZY_DICT": {
                "load-attr-method-lazy-dict-type-version-refutation",
                "load-attr-method-lazy-dict-dict-absence-refutation",
            },
            "LOAD_ATTR_METHOD_NO_DICT": {
                "load-attr-method-no-dict-type-version-refutation",
            },
            "LOAD_ATTR_METHOD_WITH_VALUES": {
                "load-attr-method-with-values-type-version-refutation",
                "load-attr-method-with-values-inline-valid-refutation",
                "load-attr-method-with-values-keys-version-refutation",
            },
            "LOAD_ATTR_NONDESCRIPTOR_NO_DICT": {
                "load-attr-nondescriptor-no-dict-type-version-refutation",
            },
            "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES": {
                "load-attr-nondescriptor-with-values-type-version-refutation",
                "load-attr-nondescriptor-with-values-inline-valid-refutation",
                "load-attr-nondescriptor-with-values-keys-version-refutation",
            },
            "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": {
                "load-attr-getattribute-type-version-refutation",
                "load-attr-getattribute-stack-space-refutation",
                "load-attr-getattribute-pep523-refutation",
                "load-attr-getattribute-function-version-refutation",
            },
            "LOAD_ATTR_PROPERTY": {
                "load-attr-property-type-version-refutation",
                "load-attr-property-stack-space-refutation",
                "load-attr-property-pep523-refutation",
                "load-attr-property-function-version-refutation",
            },
            "LOAD_ATTR_INSTANCE_VALUE": {
                "load-attr-instance-version-refutation",
                "load-attr-instance-inline-valid-refutation",
                "load-attr-instance-nonnull-refutation",
            },
            "LOAD_ATTR_SLOT": {
                "load-attr-slot-version-refutation",
                "load-attr-slot-nonnull-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            if opcode.startswith("LOAD_ATTR_CLASS"):
                renamed_plan["template_id"] = "load-attr.class-new-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

    def test_load_attr_callable_314_dialect_reuses_structural_adapters(
        self,
    ) -> None:
        evaluation_root = (
            self.project_root / "tools/cpython_specialize/generated/evaluation"
        )
        plan_path = evaluation_root / (
            "CPython314Branch8ece4daLoadAttrRemainingProtocol"
            "TemplateAssistedPlans.json"
        )
        guard_path = evaluation_root / (
            "CPython314Branch8ece4daGuardAdequacyMinimality.json"
        )
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(plan_path.read_text())["plans"]
        }
        mutations = json.loads(guard_path.read_text())["mutations"]
        expected = {
            "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": {
                "load-attr-getattribute-type-version-refutation",
                "load-attr-getattribute-stack-space-refutation",
                "load-attr-getattribute-pep523-refutation",
                "load-attr-getattribute-function-version-refutation",
            },
            "LOAD_ATTR_PROPERTY": {
                "load-attr-property-code-shape-type-version-refutation",
                "load-attr-property-code-shape-pep523-refutation",
                "load-attr-property-code-shape-code-flags-refutation",
                "load-attr-property-code-shape-kwonly-arity-refutation",
                "load-attr-property-code-shape-positional-arity-refutation",
                "load-attr-property-code-shape-stack-space-refutation",
            },
        }
        selected: list[tuple[dict[str, object], str]] = []
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "load-attr.callable-new-dialect.v9"
            actual = set()
            for mutation in mutations:
                if mutation["opcode"] != opcode:
                    continue
                kind = _adapter_kind(
                    renamed_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                if kind is not None:
                    actual.add(kind)
                    selected.append((mutation, kind))
            self.assertEqual(actual, expected_kinds)

            unsupported = deepcopy(renamed_plan)
            unsupported["template_bindings"] = [
                (
                    key,
                    "unknown-callable-frame-transfer"
                    if key == "execution_protocol"
                    else value,
                )
                for key, value in unsupported["template_bindings"]
            ]
            self.assertTrue(
                all(
                    _adapter_kind(
                        unsupported,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                    is None
                    for mutation in mutations
                    if mutation["opcode"] == opcode
                )
            )

        with tempfile.TemporaryDirectory(
            prefix="guard-load-attr-callable-314-"
        ) as tmp:
            for mutation, kind in selected:
                compiled = _compile_adapter(
                    project_root=self.project_root,
                    artifact_root=Path(tmp),
                    mutation_id=mutation["mutation_id"],
                    adapter_kind=kind,
                )
                self.assertEqual(
                    compiled["kernel_status"],
                    "passed",
                    compiled.get("kernel_stdout", "")
                    + compiled.get("kernel_stderr", ""),
                )

    def test_load_attr_direct_cache_314_dialect_reuses_adapters(self) -> None:
        evaluation_root = (
            self.project_root / "tools/cpython_specialize/generated/evaluation"
        )
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(
                (
                    evaluation_root
                    / (
                        "CPython314Branch8ece4daLoadAttrRemainingProtocol"
                        "TemplateAssistedPlans.json"
                    )
                ).read_text()
            )["plans"]
        }
        mutations = json.loads(
            (
                evaluation_root
                / "CPython314Branch8ece4daGuardAdequacyMinimality.json"
            ).read_text()
        )["mutations"]
        expected = {
            "LOAD_ATTR_INSTANCE_VALUE": {
                "load-attr-instance-version-refutation",
                "load-attr-instance-inline-valid-refutation",
                "load-attr-instance-nonnull-refutation",
            },
            "LOAD_ATTR_MODULE": {
                "load-attr-module-routing-refutation",
                "load-attr-module-keys-version-refutation",
                "load-attr-module-nonnull-refutation",
            },
            "LOAD_ATTR_SLOT": {
                "load-attr-slot-version-refutation",
                "load-attr-slot-nonnull-refutation",
            },
            "LOAD_ATTR_WITH_HINT": {
                "load-attr-with-hint-version-refutation",
                "load-attr-with-hint-dict-null-refutation",
                "load-attr-with-hint-bounds-refutation",
                "load-attr-with-hint-unicode-kind-refutation",
                "load-attr-with-hint-key-identity-refutation",
                "load-attr-with-hint-nonnull-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "load-attr.direct-new-dialect.v9"
            actual = {
                kind
                for mutation in mutations
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

            unsupported = deepcopy(renamed_plan)
            unsupported["template_bindings"] = [
                (
                    key,
                    "unknown-direct-cache-transfer"
                    if key == "part_protocol"
                    else value,
                )
                for key, value in unsupported["template_bindings"]
            ]
            self.assertTrue(
                all(
                    _adapter_kind(
                        unsupported,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                    is None
                    for mutation in mutations
                    if mutation["opcode"] == opcode
                )
            )

    def test_store_attr_adapter_routing_uses_structural_bindings(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "STORE_ATTR_INSTANCE_VALUE": {
                "store-attr-managed-inline-version-refutation",
                "store-attr-managed-inline-layout-refutation",
                "profile-store-attr-instance-lock-guard-equivalence",
            },
            "STORE_ATTR_SLOT": {
                "store-attr-object-slot-version-refutation",
                "profile-store-attr-slot-lock-guard-equivalence",
            },
            "STORE_ATTR_WITH_HINT": {
                "store-attr-dict-hint-version-refutation",
                "store-attr-dict-hint-dict-refutation",
                "store-attr-dict-hint-layout-refutation",
                "store-attr-dict-hint-key-identity-refutation",
                "store-attr-dict-hint-nonnull-refutation",
                "profile-store-attr-hint-lock-guard-equivalence",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "store-attr.new-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        locks = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"].startswith("STORE_ATTR")
            and mutation["conjunct"].get("semantic_helper")
            == "LOCK_OBJECT"
        ]
        self.assertEqual(len(locks), 3)
        self.assertTrue(
            all(
                mutation["open_obligation_reason"]
                == "profile-exclusion-gap"
                for mutation in locks
            )
        )

    def test_get_iter_adapter_routing_uses_structural_bindings(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "GET_ITER_SELF": "get-iter-self-slot-refutation",
            "GET_ITER_VIRTUAL": "get-iter-virtual-slot-refutation",
        }
        for opcode, expected_kind in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "iterator.new-dialect.v2"
            mutation = next(
                mutation
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            )
            self.assertEqual(
                _adapter_kind(
                    renamed_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                ),
                expected_kind,
            )

    def test_for_iter_and_send_routing_is_structural(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "FOR_ITER_LIST": {
                "for-iter-list-subclass-marker-refutation",
                "profile-for-iter-list-lock-result-safe-relaxation",
            },
            "FOR_ITER_TUPLE": {
                "for-iter-tuple-subclass-marker-refutation"
            },
            "FOR_ITER_RANGE": {
                "for-iter-range-final-type-guard-equivalence",
                "profile-for-iter-range-unique-safe-relaxation",
            },
            "FOR_ITER_VIRTUAL": {"for-iter-virtual-marker-refutation"},
            "FOR_ITER_GEN": {
                "for-iter-gen-final-type-guard-equivalence",
                "for-iter-gen-pep523-refutation",
                "for-iter-gen-executing-refutation",
            },
            "SEND_VIRTUAL": {
                "send-virtual-none-value-refutation",
                "send-virtual-marker-refutation",
            },
            "SEND_GEN": {
                "send-gen-executing-refutation",
                "send-gen-pep523-refutation",
                "send-gen-final-types-guard-equivalence",
            },
            "SEND_ASYNC_GEN": {
                "send-async-gen-final-type-guard-equivalence"
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "iterator.new-protocol.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        free_threaded_guards = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] in {"FOR_ITER_LIST", "FOR_ITER_RANGE"}
            and mutation["open_obligation_reason"]
            == "profile-exclusion-gap"
        ]
        self.assertEqual(len(free_threaded_guards), 2)

    def test_for_iter_finality_contract_is_source_commit_bound(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        for opcode in (
            "FOR_ITER_GEN",
            "FOR_ITER_RANGE",
            "SEND_GEN",
            "SEND_ASYNC_GEN",
        ):
            mutation = next(
                mutation
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and mutation["mutation_kind"] == "exact-type-to-subclass"
            )
            unknown_revision = deepcopy(plans[opcode])
            unknown_revision["source_commit"] = "0" * 40
            self.assertIsNone(
                _adapter_kind(
                    unknown_revision,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )

    def test_finality_catalog_uses_revision_specific_source_hashes(self) -> None:
        from tools.cpython_specialize.type_finality_contracts import (
            type_finality_contract,
        )

        commit = "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d"
        expected = {
            "PyGen_Type": (
                "9f130a9c1fac701a80116f142b5dc72b7"
                "2f004401fe5053a6510e0c768024e0f"
            ),
            "PyRangeIter_Type": (
                "01462a44bba17c63bf6ffa41e0196542e"
                "4160a6183f22581c4ce8729b7fbf556"
            ),
        }
        for symbol, digest in expected.items():
            contract = type_finality_contract(
                source_commit=commit, type_symbol=symbol
            )
            self.assertIsNotNone(contract)
            self.assertEqual(contract["source_file_sha256"], digest)

    def test_guard_equivalence_is_not_a_safe_generalization(self) -> None:
        equivalent = {
            "opcode": "FOR_ITER_GEN",
            "conjunct": {"conjunct_id": "c" * 64},
            "status": "guard-equivalent",
            "mutation_id": "1" * 64,
            "mutation_kind": "exact-type-to-subclass",
            "mutated_predicate": "subtype-check",
            "generalization_atoms_removed": ["exactness"],
            "generalization_rank": 1,
            "evidence": {"theorem": "final_type_guard_equivalent"},
        }
        self.assertEqual(
            _safe_generalization_recommendations((equivalent,)), []
        )

    def test_load_super_attr_adapter_routing_is_structural(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "LOAD_SUPER_ATTR_ATTR": {
                "load-super-attr-plain-global-refutation",
                "load-super-attr-plain-class-refutation",
            },
            "LOAD_SUPER_ATTR_METHOD": {
                "load-super-attr-method-global-refutation",
                "load-super-attr-method-class-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "load-super.new-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

    def test_resume_check_routing_and_conditional_profile_are_structural(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        for opcode in ("RESUME_CHECK", "RESUME_CHECK_JIT"):
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "control-flow.new-resume-dialect.v2"
            mutations = [
                mutation
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            ]
            routed = {
                mutation["conjunct"]["index"]: _adapter_kind(
                    renamed_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                for mutation in mutations
            }
            self.assertEqual(
                routed,
                {
                    0: "profile-resume-check-signal-clock-refutation",
                    1: "resume-check-eval-breaker-refutation",
                    2: "profile-resume-check-tlbc-index-refutation",
                },
            )
            profile_gaps = {
                mutation["conjunct"]["index"]
                for mutation in mutations
                if mutation["open_obligation_reason"]
                == "profile-exclusion-gap"
            }
            self.assertEqual(profile_gaps, {0, 2})

    def test_store_subscr_adapter_routing_is_structural(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "STORE_SUBSCR_DICT": {
                "store-subscr-dict-mapping-presence-refutation",
                "store-subscr-dict-mapping-function-refutation",
            },
            "STORE_SUBSCR_LIST_INT": {
                "store-subscr-list-index-subclass-safe-relaxation",
                "store-subscr-list-index-noncompact-exact-refutation",
                "store-subscr-list-index-noncompact-unbounded-refutation",
                "store-subscr-list-container-subclass-refutation",
                "store-subscr-list-bounds-refutation",
                "profile-store-subscr-list-lock-guard-equivalence",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "mutation.new-store-subscr.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        list_lock = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "STORE_SUBSCR_LIST_INT"
            and mutation["conjunct"].get("semantic_helper")
            == "LOCK_OBJECT"
        )
        self.assertEqual(
            list_lock["open_obligation_reason"], "profile-exclusion-gap"
        )

    def test_python_getitem_frame_adapter_routing_is_structural(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        renamed_plan = deepcopy(plans["BINARY_OP_SUBSCR_GETITEM"])
        renamed_plan["opcode"] = "RENAMED_PYTHON_GETITEM_FRAME"
        renamed_plan["template_id"] = "subscript.new-frame-dialect.v2"
        actual = {
            kind
            for mutation in report["mutations"]
            if mutation["opcode"] == "BINARY_OP_SUBSCR_GETITEM"
            and (
                kind := _adapter_kind(
                    renamed_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )
            is not None
        }
        self.assertEqual(
            actual,
            {
                "subscript-getitem-pep523-refutation",
                "subscript-getitem-heap-type-refutation",
                "subscript-getitem-cached-null-refutation",
                "subscript-getitem-function-version-refutation",
                "subscript-getitem-stack-space-refutation",
            },
        )

        held_out = json.loads(
            (
                self.project_root
                / "tools/cpython_specialize/generated/evaluation/"
                "CPython314Branch8ece4daCounterEffectInventory.json"
            ).read_text()
        )
        held_out_plan = next(
            plan
            for plan in held_out["plans"]
            if plan["opcode"] == "BINARY_OP_SUBSCR_GETITEM"
        )
        self.assertEqual(
            dict(held_out_plan["template_bindings"])["getitem_variant"],
            "python-getitem-frame-all-deopt",
        )
        for mutation in report["mutations"]:
            if mutation["opcode"] == "BINARY_OP_SUBSCR_GETITEM":
                self.assertIsNotNone(
                    _adapter_kind(
                        held_out_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )

    def test_unpack_adapter_routing_does_not_depend_on_opcode_name(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "UNPACK_SEQUENCE_LIST": {
                "unpack-list-dynamic-exactness-refutation",
                "unpack-list-dynamic-arity-refutation",
                "profile-unpack-list-lock-guard-equivalence",
            },
            "UNPACK_SEQUENCE_TUPLE": {
                "unpack-tuple-dynamic-exactness-refutation",
                "unpack-tuple-dynamic-arity-refutation",
            },
            "UNPACK_SEQUENCE_TWO_TUPLE": {
                "unpack-tuple-two-exactness-refutation",
                "unpack-tuple-two-arity-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "sequence.unpack-new-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        list_lock = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "UNPACK_SEQUENCE_LIST"
            and mutation["conjunct"].get("semantic_helper")
            == "LOCK_OBJECT"
        )
        self.assertEqual(
            list_lock["open_obligation_reason"], "profile-exclusion-gap"
        )

    def test_unpack_subclass_projection_observes_protocol_divergence(
        self,
    ) -> None:
        for container in ("list", "tuple"):
            with self.subTest(container=container):
                completed = subprocess.run(
                    [sys.executable, "-c", _unpack_runtime_script(container)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertTrue(observation["diverges"])
                self.assertNotEqual(
                    observation["generic"], observation["fast_projection"]
                )

    def test_consuming_exact_int_truthiness_adapter_compiles(self) -> None:
        with tempfile.TemporaryDirectory(prefix="guard-to-bool-exact-") as tmp:
            compiled = _compile_adapter(
                project_root=self.project_root,
                artifact_root=Path(tmp),
                mutation_id="8" * 64,
                adapter_kind="to-bool-int-exact-subclass-refutation",
            )
        self.assertEqual(
            compiled["kernel_status"],
            "passed",
            compiled.get("kernel_stdout", "")
            + compiled.get("kernel_stderr", ""),
        )

    def test_module_getattro_is_a_routing_guard_not_an_exact_type_guard(
        self,
    ) -> None:
        report = self._report()
        routing = [
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "LOAD_ATTR_MODULE"
            and "tp_getattro" in mutation["original_predicate"]
        ]
        self.assertEqual(len(routing), 1)
        self.assertEqual(
            routing[0]["mutation_kind"], "routing-predicate-deletion"
        )
        self.assertEqual(routing[0]["mutated_predicate"], "false")
        self.assertNotIn("PyObject_TypeCheck", routing[0]["mutated_predicate"])

    def test_stack_space_is_a_capacity_guard_not_a_descriptor_guard(
        self,
    ) -> None:
        report = self._report()
        stack_space = [
            mutation
            for mutation in report["mutations"]
            if "HasStackSpace" in mutation["original_predicate"]
        ]
        self.assertEqual(len(stack_space), 6)
        self.assertTrue(
            all(
                mutation["mutation_kind"]
                == "capacity-predicate-deletion"
                for mutation in stack_space
            )
        )
        self.assertTrue(
            all(
                mutation["mutated_predicate"] == "false"
                for mutation in stack_space
            )
        )

    def test_with_hint_routes_only_guards_represented_by_the_model(self) -> None:
        report = self._report()
        plan = next(
            plan
            for plan in json.loads(self.inventory.read_text())["plans"]
            if plan["opcode"] == "LOAD_ATTR_WITH_HINT"
        )
        routed = {
            kind
            for mutation in report["mutations"]
            if mutation["opcode"] == "LOAD_ATTR_WITH_HINT"
            and (
                kind := _adapter_kind(
                    plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )
            is not None
        }
        self.assertEqual(
            routed,
            {
                "load-attr-with-hint-version-refutation",
                "load-attr-with-hint-dict-null-refutation",
                "load-attr-with-hint-bounds-refutation",
                "load-attr-with-hint-unicode-kind-refutation",
                "load-attr-with-hint-key-identity-refutation",
                "load-attr-with-hint-nonnull-refutation",
            },
        )

    def test_int_binary_adapter_routing_uses_structural_operation_binding(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        operations = {
            "BINARY_OP_ADD_INT": "add",
            "BINARY_OP_MULTIPLY_INT": "multiply",
            "BINARY_OP_SUBTRACT_INT": "subtract",
        }
        for opcode, operation in operations.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(
                actual,
                {
                    f"{operation}-int-left-subclass-refutation",
                    f"{operation}-int-right-subclass-refutation",
                    f"{operation}-int-left-unbounded-subclass-refutation",
                    f"{operation}-int-right-unbounded-subclass-refutation",
                    f"{operation}-int-left-noncompact-refutation",
                    f"{operation}-int-right-noncompact-refutation",
                },
            )

        evaluation_root = (
            self.project_root / "tools/cpython_specialize/generated/evaluation"
        )
        heldout_plans = {
            plan["opcode"]: plan
            for plan in json.loads(
                (
                    evaluation_root
                    / "CPython314Branch8ece4daCounterEffectInventory.json"
                ).read_text()
            )["plans"]
        }
        heldout_mutations = json.loads(
            (
                evaluation_root
                / "CPython314Branch8ece4daGuardAdequacyMinimality.json"
            ).read_text()
        )["mutations"]
        for opcode, operation in operations.items():
            renamed_plan = deepcopy(heldout_plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_314_{opcode}"
            renamed_plan["template_id"] = "pure.exact-int-new-dialect.v9"
            actual = {
                kind
                for mutation in heldout_mutations
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(
                actual,
                {
                    f"{operation}-int-left-subclass-refutation",
                    f"{operation}-int-right-subclass-refutation",
                },
            )
            unsupported = deepcopy(renamed_plan)
            unsupported["template_bindings"] = [
                (key, "unknown-long-helper" if key == "helper" else value)
                for key, value in unsupported["template_bindings"]
            ]
            self.assertTrue(
                all(
                    _adapter_kind(
                        unsupported,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                    is None
                    for mutation in heldout_mutations
                    if mutation["opcode"] == opcode
                )
            )

    def test_float_binary_adapter_routing_uses_structural_operation_binding(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        operations = {
            "BINARY_OP_ADD_FLOAT": "add",
            "BINARY_OP_MULTIPLY_FLOAT": "multiply",
            "BINARY_OP_SUBTRACT_FLOAT": "subtract",
        }
        for opcode, operation in operations.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(
                actual,
                {
                    f"{operation}-float-left-subclass-refutation",
                    f"{operation}-float-right-subclass-refutation",
                },
            )
            consuming_plan = deepcopy(renamed_plan)
            consuming_plan["template_id"] = (
                "pure.exact-float-consuming-binary.v1"
            )
            consuming_actual = {
                _adapter_kind(
                    consuming_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            }
            self.assertEqual(
                consuming_actual - {None},
                {
                    f"{operation}-float-left-subclass-refutation",
                    f"{operation}-float-right-subclass-refutation",
                },
            )

    def test_comparison_adapter_routing_uses_structural_kind_binding(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "COMPARE_OP_FLOAT": {
                "compare-float-left-subclass-refutation",
                "compare-float-right-subclass-refutation",
            },
            "COMPARE_OP_INT": {
                "compare-int-left-subclass-refutation",
                "compare-int-right-subclass-refutation",
                "compare-int-left-unbounded-subclass-refutation",
                "compare-int-right-unbounded-subclass-refutation",
                "compare-int-left-noncompact-refutation",
                "compare-int-right-noncompact-refutation",
            },
            "COMPARE_OP_STR": {
                "compare-string-left-subclass-refutation",
                "compare-string-right-subclass-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            renamed_plan["template_id"] = "comparison.new-dialect.v9"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

            consuming_plan = deepcopy(renamed_plan)
            consuming_plan["template_id"] = (
                "comparison.exact-value-consuming.v1"
            )
            consuming_actual = {
                _adapter_kind(
                    consuming_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            }
            self.assertEqual(consuming_actual - {None}, expected_kinds)

        evaluation_root = (
            self.project_root / "tools/cpython_specialize/generated/evaluation"
        )
        heldout_plans = json.loads(
            (
                evaluation_root
                / "CPython314Branch8ece4daCounterEffectInventory.json"
            ).read_text()
        )["plans"]
        heldout_plan = next(
            plan for plan in heldout_plans if plan["opcode"] == "COMPARE_OP_INT"
        )
        heldout_mutations = [
            mutation
            for mutation in json.loads(
                (
                    evaluation_root
                    / "CPython314Branch8ece4daGuardAdequacyMinimality.json"
                ).read_text()
            )["mutations"]
            if mutation["opcode"] == "COMPARE_OP_INT"
        ]
        renamed_heldout = deepcopy(heldout_plan)
        renamed_heldout["opcode"] = "RENAMED_314_COMPARE_OP_INT"
        renamed_heldout["template_id"] = "comparison.new-consuming.v9"
        actual = {
            kind
            for mutation in heldout_mutations
            if (
                kind := _adapter_kind(
                    renamed_heldout,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
            )
            is not None
        }
        self.assertEqual(
            actual,
            {
                "compare-int-left-subclass-refutation",
                "compare-int-right-subclass-refutation",
                "compare-int-left-noncompact-refutation",
                "compare-int-right-noncompact-refutation",
            },
        )
        unsupported = deepcopy(renamed_heldout)
        unsupported["template_bindings"] = [
            (
                key,
                "unknown-selector-domain"
                if key == "selector_invariant"
                else value,
            )
            for key, value in unsupported["template_bindings"]
        ]
        self.assertTrue(
            all(
                _adapter_kind(
                    unsupported,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                is None
                for mutation in heldout_mutations
            )
        )

    def test_comparison_subclass_runtime_projections_diverge(self) -> None:
        for domain in ("int", "float", "string"):
            for side, left in (("left", True), ("right", False)):
                with self.subTest(domain=domain, side=side):
                    completed = subprocess.run(
                        [
                            sys.executable,
                            "-c",
                            _compare_runtime_script(domain, left=left),
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        completed.returncode, 0, completed.stderr
                    )
                    observation = json.loads(completed.stdout)
                    self.assertTrue(observation["generic"])
                    self.assertFalse(observation["fast_projection"])
                    self.assertTrue(observation["diverges"])

    def test_membership_adapter_routing_uses_structural_kind_binding(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "CONTAINS_OP_DICT": "contains-dict-subclass-refutation",
            "CONTAINS_OP_SET": "contains-set-subclass-refutation",
        }
        for opcode, expected_kind in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            mutation = next(
                mutation
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            )
            self.assertEqual(
                _adapter_kind(
                    renamed_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                ),
                expected_kind,
            )

    def test_membership_subclass_runtime_projections_diverge(self) -> None:
        for domain in ("dict", "set"):
            with self.subTest(domain=domain):
                completed = subprocess.run(
                    [sys.executable, "-c", _contains_runtime_script(domain)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertFalse(observation["generic"])
                self.assertTrue(observation["fast_projection"])
                self.assertTrue(observation["diverges"])

    def test_unicode_add_adapter_routing_uses_structural_kind_binding(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "BINARY_OP_ADD_UNICODE": {
                "_GUARD_NOS_UNICODE": (
                    "unicode-add-plain-left-subclass-refutation"
                ),
                "_GUARD_TOS_UNICODE": (
                    "unicode-add-plain-right-subclass-refutation"
                ),
            },
            "BINARY_OP_INPLACE_ADD_UNICODE": {
                "_GUARD_NOS_UNICODE": (
                    "unicode-add-inplace-left-subclass-refutation"
                ),
                "_GUARD_TOS_UNICODE": (
                    "unicode-add-inplace-right-subclass-refutation"
                ),
            },
        }
        for opcode, expected_by_uop in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            actual = {
                mutation["conjunct"]["uop"]: _adapter_kind(
                    renamed_plan,
                    mutation["conjunct"],
                    mutation["mutation_kind"],
                )
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
            }
            for uop, expected_kind in expected_by_uop.items():
                self.assertEqual(actual[uop], expected_kind)
            if opcode == "BINARY_OP_INPLACE_ADD_UNICODE":
                self.assertEqual(
                    actual.get("_BINARY_OP_INPLACE_ADD_UNICODE"),
                    "profile-unicode-inplace-alias-safe-relaxation",
                )
            else:
                self.assertIsNone(
                    actual.get("_BINARY_OP_INPLACE_ADD_UNICODE")
                )

        inplace_alias = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "BINARY_OP_INPLACE_ADD_UNICODE"
            and mutation["conjunct"]["uop"]
            == "_BINARY_OP_INPLACE_ADD_UNICODE"
        )
        self.assertEqual(
            inplace_alias["open_obligation_reason"],
            "profile-exclusion-gap",
        )

    def test_unicode_add_subclass_runtime_projections_diverge(self) -> None:
        for inplace in (False, True):
            for left in (False, True):
                with self.subTest(inplace=inplace, left=left):
                    completed = subprocess.run(
                        [
                            sys.executable,
                            "-c",
                            _unicode_add_runtime_script(
                                inplace=inplace,
                                left=left,
                            ),
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        completed.returncode, 0, completed.stderr
                    )
                    observation = json.loads(completed.stdout)
                    self.assertTrue(observation["diverges"])
                    self.assertNotEqual(
                        observation["generic"],
                        observation["fast_projection"],
                    )

    def test_subscript_adapter_routing_uses_structural_kind_binding(
        self,
    ) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "BINARY_OP_SUBSCR_DICT": {
                "subscript-dict-mapping-function-refutation",
                "subscript-dict-mapping-presence-refutation",
            },
            "BINARY_OP_SUBSCR_LIST_INT": {
                "subscript-list-int-bounds-refutation",
                "subscript-list-int-container-subclass-refutation",
                "subscript-list-int-index-noncompact-exact-refutation",
                "subscript-list-int-index-noncompact-unbounded-refutation",
                "subscript-list-int-index-subclass-safe-relaxation",
                "profile-subscript-list-result-safe-relaxation",
            },
            "BINARY_OP_SUBSCR_LIST_SLICE": {
                "subscript-list-slice-container-subclass-refutation",
                "subscript-list-slice-input-type-refutation",
            },
            "BINARY_OP_SUBSCR_STR_INT": {
                "subscript-str-int-ascii-layout-refutation",
                "subscript-str-int-bounds-refutation",
                "subscript-str-int-container-subclass-refutation",
                "subscript-str-int-index-noncompact-exact-refutation",
                "subscript-str-int-index-noncompact-unbounded-refutation",
                "subscript-str-int-index-subclass-safe-relaxation",
                "subscript-str-int-negative-index-refutation",
            },
            "BINARY_OP_SUBSCR_TUPLE_INT": {
                "subscript-tuple-int-bounds-refutation",
                "subscript-tuple-int-container-subclass-refutation",
                "subscript-tuple-int-index-noncompact-exact-refutation",
                "subscript-tuple-int-index-noncompact-unbounded-refutation",
                "subscript-tuple-int-index-subclass-safe-relaxation",
                "subscript-tuple-int-negative-index-refutation",
            },
            "BINARY_OP_SUBSCR_USTR_INT": {
                "subscript-ustr-int-ascii-singleton-bounds-refutation",
                "subscript-ustr-int-bounds-refutation",
                "subscript-ustr-int-container-subclass-refutation",
                "subscript-ustr-int-index-noncompact-exact-refutation",
                "subscript-ustr-int-index-noncompact-unbounded-refutation",
                "subscript-ustr-int-index-subclass-safe-relaxation",
                "subscript-ustr-int-negative-index-refutation",
            },
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        evaluation_root = (
            self.project_root / "tools/cpython_specialize/generated/evaluation"
        )
        heldout = json.loads(
            (
                evaluation_root
                / "CPython314Branch8ece4daCounterEffectInventory.json"
            ).read_text()
        )
        heldout_plan = next(
            plan
            for plan in heldout["plans"]
            if plan["opcode"] == "BINARY_OP_SUBSCR_DICT"
        )
        heldout_mutation = next(
            mutation
            for mutation in json.loads(
                (
                    evaluation_root
                    / "CPython314Branch8ece4daGuardAdequacyMinimality.json"
                ).read_text()
            )["mutations"]
            if mutation["opcode"] == "BINARY_OP_SUBSCR_DICT"
        )
        kind = _adapter_kind(
            heldout_plan,
            heldout_mutation["conjunct"],
            heldout_mutation["mutation_kind"],
        )
        self.assertEqual(
            kind, "subscript-exact-dict-container-subclass-refutation"
        )
        with tempfile.TemporaryDirectory(
            prefix="guard-subscript-exact-dict-314-"
        ) as tmp:
            compiled = _compile_adapter(
                project_root=self.project_root,
                artifact_root=Path(tmp),
                mutation_id=heldout_mutation["mutation_id"],
                adapter_kind=kind,
            )
        self.assertEqual(
            compiled["kernel_status"],
            "passed",
            compiled.get("kernel_stdout", "")
            + compiled.get("kernel_stderr", ""),
        )

    def test_subscript_container_runtime_projections_diverge(self) -> None:
        for kind in (
            "list-int",
            "list-slice",
            "tuple-int",
            "str-int",
            "ustr-int",
            "exact-dict",
        ):
            with self.subTest(kind=kind):
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        _subscript_container_runtime_script(kind),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertTrue(observation["diverges"])

    def test_subscript_int_subclass_uses_inherited_payload(self) -> None:
        for kind in ("list-int", "tuple-int", "str-int", "ustr-int"):
            with self.subTest(kind=kind):
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        _subscript_index_runtime_script(kind),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertFalse(observation["diverges"])
                self.assertFalse(observation["index_called"])

    def test_subscript_deleted_nonnegative_guard_changes_projection(
        self,
    ) -> None:
        for kind in ("tuple-int", "str-int", "ustr-int"):
            with self.subTest(kind=kind):
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        _subscript_negative_index_runtime_script(kind),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertTrue(observation["diverges"])
                self.assertEqual(observation["raw_compact_digit"], 1)

    def test_subscript_dict_custom_mapping_projection_diverges(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                _subscript_dict_routing_runtime_script(),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        observation = json.loads(completed.stdout)
        self.assertTrue(observation["diverges"])

    def test_singleton_checks_are_deleted_not_fake_subclass_relaxations(
        self,
    ) -> None:
        report = self._report()
        singleton_mutations = [
            mutation
            for mutation in report["mutations"]
            if "PyStackRef_IsNone" in mutation["original_predicate"]
            or "PyStackRef_BoolCheck" in mutation["original_predicate"]
        ]
        self.assertEqual(len(singleton_mutations), 3)
        self.assertTrue(
            all(
                mutation["mutation_kind"]
                == "singleton-identity-deletion"
                for mutation in singleton_mutations
            )
        )
        self.assertTrue(
            all(
                mutation["mutated_predicate"] == "false"
                for mutation in singleton_mutations
            )
        )
        self.assertTrue(
            all(
                "isinstance" not in mutation["mutated_predicate"]
                for mutation in singleton_mutations
            )
        )

    def test_py_type_mutation_grammar_distinguishes_identity_and_routing(
        self,
    ) -> None:
        report = self._report()
        mapping_slot_mutations = [
            mutation
            for mutation in report["mutations"]
            if "Py_TYPE" in mutation["original_predicate"]
            and "tp_as_mapping" in mutation["original_predicate"]
        ]
        self.assertEqual(len(mapping_slot_mutations), 4)
        self.assertTrue(
            all(
                mutation["mutation_kind"]
                == "routing-predicate-deletion"
                and mutation["mutated_predicate"] == "false"
                for mutation in mapping_slot_mutations
            )
        )

        generator_identity = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "FOR_ITER_GEN"
            and "Py_TYPE" in mutation["original_predicate"]
        )
        self.assertEqual(
            generator_identity["mutated_predicate"],
            "! PyObject_TypeCheck ( gen , & PyGen_Type )",
        )

        nested_identity = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_BOUND_METHOD_EXACT_ARGS"
            and "Py_TYPE" in mutation["original_predicate"]
        )
        self.assertEqual(
            (
                nested_identity["mutation_kind"],
                nested_identity["mutated_predicate"],
            ),
            ("conjunct-deletion", "false"),
        )

        method_descriptor_identity = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "CALL_METHOD_DESCRIPTOR_FAST"
            and "PyMethodDescr_Type" in mutation["original_predicate"]
        )
        self.assertEqual(
            (
                method_descriptor_identity["mutation_kind"],
                method_descriptor_identity["mutated_predicate"],
            ),
            ("conjunct-deletion", "false"),
        )

        exclusion_mutations = [
            mutation
            for mutation in report["mutations"]
            if "Py_TYPE" in mutation["original_predicate"]
            and " == & " in mutation["original_predicate"]
        ]
        self.assertTrue(exclusion_mutations)
        self.assertTrue(
            all(
                mutation["mutation_kind"]
                in {"conjunct-deletion", "routing-predicate-deletion"}
                and mutation["mutated_predicate"] == "false"
                for mutation in exclusion_mutations
            )
        )
        self.assertFalse(
            any(
                "Py_TYPE" in mutation["original_predicate"]
                and "PyObject_TypeCheck" in mutation["mutated_predicate"]
                and (
                    " != & " in mutation["mutated_predicate"]
                    or " == & " in mutation["mutated_predicate"]
                    or "->" in mutation["mutated_predicate"]
                )
                for mutation in report["mutations"]
            )
        )

    def test_truthiness_adapter_routing_uses_structural_kind_binding(self) -> None:
        report = self._report()
        plans = {
            plan["opcode"]: plan
            for plan in json.loads(self.inventory.read_text())["plans"]
        }
        expected = {
            "TO_BOOL_ALWAYS_TRUE": {
                "to-bool-always-true-version-refutation"
            },
            "TO_BOOL_BOOL": {"to-bool-bool-singleton-refutation"},
            "TO_BOOL_INT": {
                "to-bool-int-subclass-refutation",
                "to-bool-int-unbounded-subclass-refutation",
                "to-bool-int-noncompact-safe-relaxation",
            },
            "TO_BOOL_LIST": {"to-bool-list-subclass-refutation"},
            "TO_BOOL_NONE": {"to-bool-none-singleton-refutation"},
            "TO_BOOL_STR": {"to-bool-string-subclass-refutation"},
        }
        for opcode, expected_kinds in expected.items():
            renamed_plan = deepcopy(plans[opcode])
            renamed_plan["opcode"] = f"RENAMED_{opcode}"
            if opcode == "TO_BOOL_ALWAYS_TRUE":
                renamed_plan["template_id"] = "truthiness.new-dialect.v2"
            actual = {
                kind
                for mutation in report["mutations"]
                if mutation["opcode"] == opcode
                and (
                    kind := _adapter_kind(
                        renamed_plan,
                        mutation["conjunct"],
                        mutation["mutation_kind"],
                    )
                )
                is not None
            }
            self.assertEqual(actual, expected_kinds)

        exact_plan = deepcopy(plans["TO_BOOL_INT"])
        exact_plan["opcode"] = "RENAMED_TO_BOOL_EXACT_INT"
        exact_plan["template_bindings"] = [
            (key, "KIntExact" if key == "truth_kind" else value)
            for key, value in exact_plan["template_bindings"]
        ]
        exact_mutation = next(
            mutation
            for mutation in report["mutations"]
            if mutation["opcode"] == "TO_BOOL_INT"
            and mutation["mutation_kind"] == "exact-type-to-subclass"
        )
        self.assertEqual(
            _adapter_kind(
                exact_plan,
                exact_mutation["conjunct"],
                exact_mutation["mutation_kind"],
            ),
            "to-bool-int-exact-subclass-refutation",
        )

    def test_truthiness_runtime_projections_diverge(self) -> None:
        for domain in ("bool", "none", "int", "list", "string"):
            with self.subTest(domain=domain):
                completed = subprocess.run(
                    [sys.executable, "-c", _to_bool_runtime_script(domain)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertTrue(observation["diverges"])

    def test_one_arg_builtin_runtime_projections_diverge(self) -> None:
        for kind in ("str", "tuple", "type"):
            for removed in ("self-null", "callable-identity"):
                with self.subTest(kind=kind, removed=removed):
                    completed = subprocess.run(
                        [
                            sys.executable,
                            "-c",
                            _call_one_arg_runtime_script(
                                kind, removed=removed
                            ),
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        completed.returncode, 0, completed.stderr
                    )
                    observation = json.loads(completed.stdout)
                    self.assertTrue(observation["diverges"])

    def test_fixed_purpose_one_arg_runtime_projections_diverge(self) -> None:
        cases = (
            ("builtin-o", "arity"),
            ("builtin-o", "recursion"),
            ("len", "self-null"),
            ("len", "callable-identity"),
        )
        for variant, removed in cases:
            with self.subTest(variant=variant, removed=removed):
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        _call_fixed_purpose_runtime_script(
                            variant, removed=removed
                        ),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertTrue(observation["diverges"])

    def test_alloc_init_runtime_projections_diverge(self) -> None:
        for removed in (
            "self-null",
            "callable-type",
            "type-version",
            "recursion",
        ):
            with self.subTest(removed=removed):
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        _call_alloc_init_runtime_script(removed),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                observation = json.loads(completed.stdout)
                self.assertTrue(observation["diverges"])

    def test_validator_rejects_a_conclusion_without_kernel_evidence(self) -> None:
        report = self._report()
        mutated = deepcopy(report)
        mutated["mutations"][0]["status"] = "guard-necessary"
        mutated["mutation_status"] = {
            "guard-necessary": 1,
            "open-obligation": len(mutated["mutations"]) - 1,
        }
        # Rebinding the outer report identity must not hide the missing proof.
        from tools.cpython_specialize.guard_analysis import _identity

        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any("without kernel evidence" in error for error in errors), errors
        )

    def test_validator_rejects_tampered_finality_contract(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        equivalent = next(
            mutation
            for mutation in stored["mutations"]
            if mutation["opcode"] in {"FOR_ITER_GEN", "FOR_ITER_RANGE"}
            and mutation["status"] == "guard-equivalent"
        )
        equivalent["evidence"]["source_contract"]["flags_expression"] += (
            " | Py_TPFLAGS_BASETYPE"
        )
        equivalent["evidence"]["evidence_id"] = _identity(
            equivalent["evidence"], "evidence_id"
        )
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "source contract mismatch" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_tampered_pycfunction_domain_contract(
        self,
    ) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        equivalent = next(
            mutation
            for mutation in stored["mutations"]
            if mutation["opcode"] == "CALL_BUILTIN_O"
            and mutation["status"] == "guard-equivalent"
        )
        equivalent["evidence"]["source_contract"]["retained_guard"] = (
            "true"
        )
        equivalent["evidence"]["evidence_id"] = _identity(
            equivalent["evidence"], "evidence_id"
        )
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "source contract mismatch" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_tampered_vectorcall_dispatch_contract(
        self,
    ) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        relaxed = next(
            mutation
            for mutation in stored["mutations"]
            if mutation["opcode"] == "CALL_NON_PY_GENERAL"
            and mutation["status"] == "safe-relaxation"
        )
        relaxed["evidence"]["source_contract"]["source_files"][0][
            "source_file_sha256"
        ] = "0" * 64
        relaxed["evidence"]["evidence_id"] = _identity(
            relaxed["evidence"], "evidence_id"
        )
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any("source contract mismatch" in error for error in errors),
            errors,
        )

    def test_validator_rejects_relaxation_under_insufficient_original(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        dominated = next(
            mutation
            for mutation in mutated["mutations"]
            if mutation["opcode"] == "CALL_EX_PY"
        )
        dominated["status"] = "safe-relaxation"
        dominated["open_obligation_reason"] = None
        dominated["optimization_candidate"] = True
        mutated["mutation_status"] = {
            **mutated["mutation_status"],
            "open-obligation": mutated["mutation_status"]["open-obligation"] - 1,
            "safe-relaxation": 1,
        }
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "under an insufficient original guard" in error
                for error in errors
            ),
            errors,
        )

    def test_repaired_call_guards_route_to_kernel_checked_components(
        self,
    ) -> None:
        source_commit = "0a6fa6274a6c0ab38758302e85e1625920dbd2ad"
        call_ex_plan = {
            "source_commit": source_commit,
            "positive_proof_binding": {"family": "CALL_FUNCTION_EX"},
            "template_bindings": [
                ("value_domain", "python-extended-call-with-frame-and-exception-effects"),
                ("generic_operation", "python-extended-call-with-frame-and-exception-effects"),
                ("call_extended_kind", "ExtendedPythonGuarded"),
                (
                    "execution_protocol",
                    "tuple-normalization+extended-binding+recursion-guard+frame-transfer",
                ),
            ],
        }
        call_kw_plan = {
            "source_commit": source_commit,
            "positive_proof_binding": {"family": "CALL_KW"},
            "template_bindings": [
                ("value_domain", "python-keyword-call-with-frame-and-exception-effects"),
                ("generic_operation", "python-keyword-call-with-frame-and-exception-effects"),
                ("call_extended_kind", "KeywordBoundPython"),
                (
                    "stability_protocol",
                    "function-version-invalidation+default-vectorcall",
                ),
                (
                    "execution_protocol",
                    "bound-method-keyword-binding+recursion-guard+frame-transfer",
                ),
            ],
        }
        cases = (
            (
                call_ex_plan,
                {"uop": "_CHECK_PEP_523", "predicate": "IS_PEP523_HOOKED ( tstate )", "index": 0},
                "conjunct-deletion",
                "call-extended-python-frame-pep523-refutation",
            ),
            (
                call_ex_plan,
                {"uop": "_CHECK_IS_PY_CALLABLE_EX", "predicate": "Py_TYPE ( func ) != & PyFunction_Type", "index": 1},
                "exact-type-to-subclass",
                "call-ex-python-function-finality-guard-equivalence",
            ),
            (
                call_ex_plan,
                {"uop": "_CHECK_IS_PY_CALLABLE_EX", "predicate": "func -> vectorcall != _PyFunction_Vectorcall", "index": 2},
                "conjunct-deletion",
                "call-extended-python-frame-default-vectorcall-refutation",
            ),
            (
                call_ex_plan,
                {"uop": "_CHECK_RECURSION_REMAINING", "predicate": "tstate -> py_recursion_remaining <= 1", "index": 3},
                "recursion-threshold-relaxation",
                "call-ex-python-recursion-threshold-safe-relaxation",
            ),
            (
                call_ex_plan,
                {"uop": "_CHECK_RECURSION_REMAINING", "predicate": "tstate -> py_recursion_remaining <= 1", "index": 3},
                "conjunct-deletion",
                "call-ex-python-recursion-guard-deletion-refutation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_PEP_523", "predicate": "IS_PEP523_HOOKED ( tstate )", "index": 0},
                "conjunct-deletion",
                "call-keyword-bound-frame-pep523-refutation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_METHOD_VERSION_KW", "predicate": "Py_TYPE ( callable_o ) != & PyMethod_Type", "index": 1},
                "conjunct-deletion",
                "call-keyword-bound-frame-method-shape-refutation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_METHOD_VERSION_KW", "semantic_helper": "PyFunction_Check", "predicate": "! PyFunction_Check ( func )", "index": 2},
                "version-equality-deletion",
                "call-keyword-bound-frame-function-shape-refutation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_METHOD_VERSION_KW", "predicate": "func -> func_version != func_version", "index": 3},
                "version-equality-deletion",
                "call-keyword-bound-frame-function-version-refutation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_METHOD_VERSION_KW", "semantic_helper": "PyStackRef_IsNull", "predicate": "! PyStackRef_IsNull ( null )", "index": 4},
                "version-equality-deletion",
                "call-keyword-bound-frame-self-null-refutation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_RECURSION_REMAINING", "predicate": "tstate -> py_recursion_remaining <= 1", "index": 5},
                "recursion-threshold-relaxation",
                "call-kw-bound-method-recursion-threshold-safe-relaxation",
            ),
            (
                call_kw_plan,
                {"uop": "_CHECK_RECURSION_REMAINING", "predicate": "tstate -> py_recursion_remaining <= 1", "index": 5},
                "conjunct-deletion",
                "call-kw-bound-method-recursion-guard-deletion-refutation",
            ),
        )
        routed = [
            _adapter_kind(plan, conjunct, mutation_kind)
            for plan, conjunct, mutation_kind, _ in cases
        ]
        self.assertEqual(routed, [expected for *_, expected in cases])

        newly_added = sorted(
            kind
            for kind in set(routed)
            if kind is not None
            and not kind.startswith("call-ex-python-recursion-")
            and not kind.startswith("call-kw-bound-method-recursion-")
        )
        with tempfile.TemporaryDirectory() as directory:
            artifact_root = Path(directory)
            for index, adapter_kind in enumerate(newly_added):
                evidence = _compile_adapter(
                    project_root=self.project_root,
                    artifact_root=artifact_root,
                    mutation_id=f"{index:064x}",
                    adapter_kind=adapter_kind,
                )
                self.assertEqual(evidence["kernel_status"], "passed")

    def test_validator_rejects_tampered_guard_strengthening(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        repair = mutated["guard_strengthening_candidates"][0]
        repair["added_source_guard"]["success_predicate"] = (
            "0 < py_recursion_remaining"
        )
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "strengthening identity field changed" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_tampered_guard_strengthening_kernel_binding(
        self,
    ) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        repair = stored["guard_strengthening_candidates"][0]
        repair["evidence"]["theorem"] = "Invented.repaired_guard_refinement"
        repair["evidence"]["evidence_id"] = _identity(
            repair["evidence"], "evidence_id"
        )
        recommendation = next(
            item
            for item in stored["guard_strengthening_recommendations"]
            if item["repair_id"] == repair["repair_id"]
        )
        recommendation["theorem"] = "Invented.repaired_guard_refinement"
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "strengthening theorem binding mismatch" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_tampered_repair_generalization(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        relaxation = next(
            mutation
            for mutation in mutated["guard_repair_mutations"]
            if mutation["mutation_kind"] == "recursion-threshold-relaxation"
        )
        relaxation["mutated_source_guard"]["success_predicate"] = (
            "true"
        )
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "repair mutation identity field changed" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_unproved_global_guard_recommendation(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        relaxation = next(
            mutation
            for mutation in mutated["guard_repair_mutations"]
            if mutation["mutation_kind"] == "recursion-threshold-relaxation"
        )
        relaxation["source_realization"][
            "global_shared_helper_change_proved"
        ] = True
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "repair mutation identity field changed" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_tampered_shared_threshold_verdict(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        mutated["shared_recursion_threshold_analysis"][
            "global_shared_helper_change_status"
        ] = "proved"
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "shared recursion threshold aggregate verdict mismatch"
                in error
                for error in errors
            ),
            errors,
        )
    def test_validator_rejects_tampered_threshold_source_scope(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        threshold = next(
            mutation
            for mutation in mutated["mutations"]
            if mutation["mutation_kind"]
            == "recursion-threshold-relaxation"
        )
        threshold["source_realization"][
            "global_shared_helper_change_proved"
        ] = True
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "source-realization mismatch" in error
                for error in errors
            ),
            errors,
        )
    def test_validator_rejects_tampered_repair_domain_witness(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        relaxation = next(
            mutation
            for mutation in stored["guard_repair_mutations"]
            if mutation["status"] == "safe-relaxation"
        )
        invented = "Invented.relaxation_strictly_extends_repaired_guard"
        relaxation["evidence"]["domain_extension_theorem"] = invented
        relaxation["evidence"]["evidence_id"] = _identity(
            relaxation["evidence"], "evidence_id"
        )
        recommendation = next(
            item
            for item in stored[
                "guard_repair_safe_generalization_recommendations"
            ]
            if item["repair_id"] == relaxation["repair_id"]
        )
        recommended_mutation = next(
            item
            for item in recommendation["maximal_proven_relaxations"]
            if item["repair_mutation_id"]
            == relaxation["repair_mutation_id"]
        )
        recommended_mutation["domain_extension_theorem"] = invented
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "repair domain-extension theorem mismatch" in error
                for error in errors
            ),
            errors,
        )

    def test_validator_rejects_tampered_threshold_domain_witness(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        relaxation = next(
            mutation
            for mutation in stored["mutations"]
            if mutation["mutation_kind"]
            == "recursion-threshold-relaxation"
            and mutation["status"] == "safe-relaxation"
        )
        invented = "Invented.relaxation_strictly_extends_original_guard"
        relaxation["evidence"]["domain_extension_theorem"] = invented
        relaxation["evidence"]["evidence_id"] = _identity(
            relaxation["evidence"], "evidence_id"
        )
        recommendation = next(
            item
            for item in stored["safe_generalization_recommendations"]
            if item["opcode"] == relaxation["opcode"]
        )
        recommended = next(
            item
            for item in recommendation["maximal_proven_relaxations"]
            if item["mutation_id"] == relaxation["mutation_id"]
        )
        recommended["domain_extension_theorem"] = invented
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any(
                "domain-extension theorem mismatch" in error
                for error in errors
            ),
            errors,
        )
    def test_validator_rejects_tampered_threshold_transfer_depth(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        stored_path = (
            self.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        stored = json.loads(stored_path.read_text())
        alloc = next(
            mutation
            for mutation in stored["mutations"]
            if mutation["opcode"] == "CALL_ALLOC_AND_ENTER_INIT"
            and mutation["mutation_kind"]
            == "recursion-threshold-relaxation"
        )
        alloc["evidence"]["source_contract"][
            "required_frame_transfers"
        ] = 1
        alloc["evidence"]["evidence_id"] = _identity(
            alloc["evidence"], "evidence_id"
        )
        stored["report_id"] = _identity(stored, "report_id")
        errors = validate_guard_analysis_report(
            stored, project_root=self.project_root
        )
        self.assertTrue(
            any("source contract mismatch" in error for error in errors),
            errors,
        )

    def test_validator_recomputes_generalization_order_and_recommendations(self) -> None:
        from tools.cpython_specialize.guard_analysis import _identity

        report = self._report()
        mutated = deepcopy(report)
        mutated["mutations"][0]["generalization_rank"] = 99
        mutated["safe_generalization_recommendations"] = [
            {"opcode": "invented-safe-guard"}
        ]
        mutated["report_id"] = _identity(mutated, "report_id")
        errors = validate_guard_analysis_report(
            mutated, project_root=self.project_root
        )
        self.assertTrue(
            any("generalization rank mismatch" in error for error in errors),
            errors,
        )
        self.assertTrue(
            any("generalization recommendations mismatch" in error for error in errors),
            errors,
        )

    def test_kernel_timeout_is_not_a_negative_witness(self) -> None:
        with tempfile.TemporaryDirectory(prefix="guard-timeout-test-") as tmp:
            with patch(
                "tools.cpython_specialize.guard_analysis.subprocess.run",
                side_effect=subprocess.TimeoutExpired(["coqc"], 60),
            ):
                compiled = _compile_adapter(
                    project_root=self.project_root,
                    artifact_root=Path(tmp),
                    mutation_id="0" * 64,
                    adapter_kind="add-int-left-subclass-refutation",
                )
        self.assertEqual(compiled["kernel_status"], "timeout")

    def test_replay_cli_writes_and_checks_content_addressed_receipt(self) -> None:
        with tempfile.TemporaryDirectory(prefix="guard-replay-receipt-") as tmp:
            root = Path(tmp)
            report_path = root / "guard.json"
            result_path = root / "replay.json"
            report_path.write_text(
                json.dumps(
                    {
                        "report_id": "guard-report",
                        "source_commit": "c" * 40,
                        "proof_implementation_sha256": "f" * 64,
                    },
                    sort_keys=True,
                )
            )
            with patch(
                "tools.cpython_specialize.guard_analysis_cli."
                "replay_guard_analysis_report",
                return_value="guard-report",
            ):
                self.assertEqual(
                    guard_cli_main(
                        [
                            "replay",
                            "--report",
                            str(report_path),
                            "--project-root",
                            str(root),
                            "--result-out",
                            str(result_path),
                        ]
                    ),
                    0,
                )
                result = json.loads(result_path.read_text())
                result_id = result.pop("result_id")
                result["result_id"] = ""
                self.assertEqual(result_id, sha256_text(canonical_json(result)))
                self.assertEqual(
                    guard_cli_main(
                        [
                            "replay",
                            "--report",
                            str(report_path),
                            "--project-root",
                            str(root),
                            "--result-out",
                            str(result_path),
                            "--check-result",
                        ]
                    ),
                    0,
                )


if __name__ == "__main__":
    unittest.main()
