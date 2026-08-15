from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch as mock_patch

from ci.cpython_guard_replay import portable_guard_report_errors
from tools.cpython_specialize.guard_ab_evaluation import (
    _CALL_PY_EXACT_ARGS_RECURSION,
    _CALL_PY_GENERAL_RECURSION,
    _CALL_BOUND_METHOD_EXACT_ARGS_RECURSION,
    _CALL_BOUND_METHOD_GENERAL_RECURSION,
    _CALL_KW_PY_RECURSION,
    _CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE,
    _CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS_SUBTYPE,
    _CALL_METHOD_DESCRIPTOR_NOARGS_SUBTYPE,
    _CALL_METHOD_DESCRIPTOR_O_SUBTYPE,
    _CALL_LIST_APPEND_SUBTYPE,
    _CALL_EX_NON_PY_GENERAL_PYFUNCTION,
    _CALL_KW_NON_PY_PYFUNCTION,
    _CALL_KW_NON_PY_BOUND_METHOD,
    _CALL_NON_PY_GENERAL_PYFUNCTION,
    _CALL_NON_PY_GENERAL_BOUND_METHOD,
    GuardABEvaluationError,
    _LIST_SUBSCR_INT_SUBCLASS,
    _RUNTIME_PROFILES,
    _USTR_SUBSCR_INT_SUBCLASS,
    _runtime_profile,
    _reviewed_source_contract,
    _identity,
    _mutate_source,
    _mutate_to_bool_source,
    build_guard_ab_evaluation,
    load_guard_report,
    materialize_guard_patch,
    validate_guard_ab_evaluation,
    validate_guard_patch_manifest,
)
from tools.cpython_specialize.guard_ab_cli import (
    _materialize_family,
    _project_output,
)



MUTATION_ID = (
    "13c9588ea95868b138553f88df5f5c45031e406244d09ee52a5791fe9122c691"
)
LIST_SUBSCR_MUTATION_ID = (
    "f25d9f7c0fd60d5a7ae58b8b6177e4b9468df4e5779a1bb864745bd970073ad6"
)
COMPACT_INT_SUBCLASS_MUTATIONS = {
    "BINARY_OP_SUBSCR_LIST_INT": LIST_SUBSCR_MUTATION_ID,
    "BINARY_OP_SUBSCR_STR_INT": (
        "069a0a09f613504e3face5564a6b4ca3e8f4e2e1167bf60075d3cb51047fa751"
    ),
    "BINARY_OP_SUBSCR_USTR_INT": (
        "be98b34f3109ab542343f8d8237f48b01a01663865120fd752aa8955a09a7877"
    ),
    "BINARY_OP_SUBSCR_TUPLE_INT": (
        "658c91086affca0be06db98546dbaf38777043d436879730fd42dc2228b15bf6"
    ),
    "STORE_SUBSCR_LIST_INT": (
        "799e7976473586bc155581db8cdad38c977b5bf875efe12682c5b43399432a92"
    ),
}
RECURSION_THRESHOLD_MUTATIONS = {
    "CALL_BOUND_METHOD_EXACT_ARGS": (
        "47b3614c72d37fbbd063ebf7b6f6107251d711aa03e86a16bf7a9e941549c459"
    ),
    "CALL_BOUND_METHOD_GENERAL": (
        "7d18d335187158a8e19ef4c5677cdcdc49f624441862622b30f3c6ccab715c6f"
    ),
    "CALL_KW_PY": (
        "4a7cefe54a686120a1a7f954af0907b3ebf049be055bafc0444940ff73ea6d13"
    ),
    "CALL_PY_EXACT_ARGS": (
        "b25749d0e7ab87c338e3a4963b91f2d643028137c26cd870dbc5a102c1e1680f"
    ),
    "CALL_PY_GENERAL": (
        "48b86188ad25ec406cfb25cb388012de65f3d6f46f4208ff4401d924a84ed9e6"
    ),
}
METHOD_DESCRIPTOR_SUBTYPE_MUTATIONS = {
    "CALL_METHOD_DESCRIPTOR_FAST": (
        "5bb4574a69fe10b7536a35e8743efe2ef75a99c39759b16d208bff3cf3f7d31e"
    ),
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": (
        "84e4e62d16091d4b9be4b8efbb5415ee413c9355a4717d0604a3915dea7b7af4"
    ),
    "CALL_METHOD_DESCRIPTOR_NOARGS": (
        "7f841727a37953d627cf3c25b7dc5765cc817c657834129e72ea73d480a4821d"
    ),
    "CALL_METHOD_DESCRIPTOR_O": (
        "bae97201ad538f6019b060c3766487196fae313dc3fbfeaa81ee10dc08674135"
    ),
}
ROUTING_PREDICATE_DELETION_MUTATIONS = {
    "CALL_EX_NON_PY_GENERAL/python-function": (
        "8440a2c43f6ab676854a88f4869ebbec6c1de5a04e9b40675161ac9dee109db6"
    ),
    "CALL_KW_NON_PY/python-function": (
        "9767a7c1f73939f081a8293aa3b4fd5492ecf7c2fb63e1323eb654b882e51509"
    ),
    "CALL_KW_NON_PY/bound-method": (
        "f03b41af1bfcd3ec3092c1ce5209d07d39ed99e584380943b25e565263095fda"
    ),
    "CALL_NON_PY_GENERAL/python-function": (
        "b5d9d6bdd99bec68019c499a6d2f064c3f241e733d29dc7f58482b3fd58ad9bc"
    ),
    "CALL_NON_PY_GENERAL/bound-method": (
        "54d1d241f39a14fe442045e1980d256668d6e8739fa506aa2d363ab7ab8d56c5"
    ),
}
CALL_LIST_APPEND_SUBTYPE_MUTATION_ID = (
    "58f43e37b8a805e414cd5f2144a03fcc53290ce00ad5d8746480b55f74d3236e"
)
UNSAFE_TWO_FRAME_RECURSION_MUTATION_ID = (
    "4e45f33a1870404774f765b24e37d015fdfeaa3cd5eda1653a720fe26d93ccbc"
)
REVIEWED_MUTATION_IDS = {
    MUTATION_ID,
    *COMPACT_INT_SUBCLASS_MUTATIONS.values(),
    *RECURSION_THRESHOLD_MUTATIONS.values(),
    *METHOD_DESCRIPTOR_SUBTYPE_MUTATIONS.values(),
    *ROUTING_PREDICATE_DELETION_MUTATIONS.values(),
    CALL_LIST_APPEND_SUBTYPE_MUTATION_ID,
}



class GuardABEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = Path(__file__).resolve().parents[3]
        default = cls.project_root.parent / "cpython-callkw-315b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.report_path = (
            cls.project_root
            / "tools/cpython_specialize/generated/evaluation/"
            "CPython315GuardAdequacyMinimality.json"
        )
        # The frozen report's original-guard [.vo] bytes embed their build
        # path and are absent or different in a clean checkout.  The CI guard
        # replay recompiles and stable-compares those bindings; this A/B suite
        # consumes the same portable validation so it can test the downstream
        # patch/evaluation layer on any machine.
        with mock_patch(
            "tools.cpython_specialize.guard_ab_evaluation."
            "validate_guard_analysis_report",
            side_effect=lambda report, *, project_root: (
                portable_guard_report_errors(
                    report, project_root=project_root
                )
            ),
        ):
            cls.report = load_guard_report(
                cls.report_path, project_root=cls.project_root
            )
        cls.manifest, cls.patch_text = materialize_guard_patch(
            cls.report, MUTATION_ID, cls.cpython_root
        )
        cls.list_manifest, cls.list_patch_text = materialize_guard_patch(
            cls.report, LIST_SUBSCR_MUTATION_ID, cls.cpython_root
        )

    def test_materialization_is_bound_to_proof_and_rule_local(self) -> None:
        validate_guard_patch_manifest(self.manifest, patch=self.patch_text)
        self.assertEqual(
            self.manifest["patch_scope"], "rule-local-new-guard-variant"
        )
        self.assertEqual(
            self.manifest["proof"]["status"], "safe-relaxation"
        )
        self.assertEqual(
            self.manifest["extraction_postcondition"]["guard_uop"],
            "_GUARD_TOS_EXACT_INT",
        )
        self.assertIn("-            _GUARD_TOS_INT +", self.patch_text)
        self.assertIn("+            _GUARD_TOS_EXACT_INT +", self.patch_text)
        self.assertIn("EXIT_IF(!PyLong_CheckExact(value_o));", self.patch_text)

    def test_list_subscript_materialization_covers_safe_consumers(self) -> None:
        validate_guard_patch_manifest(
            self.list_manifest, patch=self.list_patch_text
        )
        self.assertEqual(
            self.list_manifest["extraction_postcondition"]["guard_uop"],
            "_GUARD_TOS_COMPACT_INT",
        )
        self.assertEqual(
            self.list_manifest["patch_scope"],
            "rule-local-new-guard-variant-and-safe-consumers",
        )
        self.assertIn("EXIT_IF(!PyLong_Check(value_o)", self.list_patch_text)
        self.assertIn("assert(PyLong_Check(sub));", self.list_patch_text)
        self.assertIn(
            "_BINARY_OP_SUBSCR_LIST_INT + POP_TOP + POP_TOP",
            self.list_patch_text,
        )
        self.assertNotIn(
            "-            EXIT_IF(!_PyLong_CheckExactAndCompact(value_o));",
            self.list_patch_text,
        )

    def test_compact_int_subclass_family_materializes_five_rules(self) -> None:
        for opcode, mutation_id in COMPACT_INT_SUBCLASS_MUTATIONS.items():
            with self.subTest(opcode=opcode):
                manifest, patch_text = materialize_guard_patch(
                    self.report, mutation_id, self.cpython_root
                )
                validate_guard_patch_manifest(manifest, patch=patch_text)
                self.assertEqual(manifest["opcode"], opcode)
                self.assertEqual(
                    manifest["realized_predicate"]["mutated"],
                    "! PyLong_Check && compact-payload ( value_o )",
                )
                self.assertTrue(
                    manifest["source_lowering"]["consumer_adaptations"]
                )
                self.assertEqual(
                    manifest["status"], "materialized-not-runtime-validated"
                )
                self.assertFalse(manifest["upstream_ready"])

    def test_recursion_threshold_family_materializes_only_one_frame_rules(
        self,
    ) -> None:
        for opcode, mutation_id in RECURSION_THRESHOLD_MUTATIONS.items():
            with self.subTest(opcode=opcode):
                manifest, patch_text = materialize_guard_patch(
                    self.report, mutation_id, self.cpython_root
                )
                validate_guard_patch_manifest(manifest, patch=patch_text)
                self.assertEqual(manifest["opcode"], opcode)
                self.assertEqual(
                    manifest["patch_scope"],
                    "rule-local-new-guard-variant",
                )
                contract = manifest["proof_source_contract"]
                self.assertEqual(contract["required_frame_transfers"], 1)
                self.assertFalse(
                    contract["source_realization"]
                    ["global_shared_helper_change_proved"]
                )
                protected = manifest["extraction_postcondition"][
                    "protected_original_guards"
                ]
                self.assertEqual(set(protected), {"CALL_ALLOC_AND_ENTER_INIT"})
                self.assertIn(
                    "op(_CHECK_RECURSION_REMAINING_ONE_FRAME",
                    patch_text,
                )
                self.assertIn(
                    "+            _CHECK_RECURSION_REMAINING_ONE_FRAME +",
                    patch_text,
                )

    def test_two_frame_recursion_consumer_is_not_materialized(self) -> None:
        with self.assertRaisesRegex(
            GuardABEvaluationError,
            "not a kernel-checked safe relaxation",
        ):
            materialize_guard_patch(
                self.report,
                UNSAFE_TWO_FRAME_RECURSION_MUTATION_ID,
                self.cpython_root,
            )

    def test_recursion_transfer_contract_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        mutation_id = RECURSION_THRESHOLD_MUTATIONS["CALL_PY_EXACT_ARGS"]
        mutation = next(
            item
            for item in changed["mutations"]
            if item["mutation_id"] == mutation_id
        )
        mutation["evidence"]["source_contract"][
            "required_frame_transfers"
        ] = 2
        with self.assertRaisesRegex(
            GuardABEvaluationError,
            "not exactly one frame",
        ):
            materialize_guard_patch(
                changed, mutation_id, self.cpython_root
            )

    def test_recursion_runtime_profiles_cover_all_one_frame_rules(
        self,
    ) -> None:
        adapters = (
            _CALL_PY_EXACT_ARGS_RECURSION,
            _CALL_PY_GENERAL_RECURSION,
            _CALL_BOUND_METHOD_EXACT_ARGS_RECURSION,
            _CALL_BOUND_METHOD_GENERAL_RECURSION,
            _CALL_KW_PY_RECURSION,
        )
        for adapter in adapters:
            with self.subTest(opcode=adapter.opcode):
                reviewed = _runtime_profile(adapter)
                self.assertEqual(reviewed.specialized_opcode, adapter.opcode)
                self.assertEqual(
                    reviewed.new_domain,
                    "py-recursion-remaining-equals-one",
                )
                self.assertEqual(reviewed.baseline_minimum_misses, 1)
                self.assertTrue(reviewed.baseline_final_specialized)
        bound_exact = _runtime_profile(
            _CALL_BOUND_METHOD_EXACT_ARGS_RECURSION
        )
        self.assertEqual(bound_exact.baseline_expected_hits, 1)
        self.assertEqual(bound_exact.patched_expected_hits, 2)
        for adapter in (
            _CALL_PY_GENERAL_RECURSION,
            _CALL_BOUND_METHOD_GENERAL_RECURSION,
            _CALL_KW_PY_RECURSION,
        ):
            self.assertEqual(
                _runtime_profile(adapter).patched_expected_hits,
                0,
            )

    def test_method_descriptor_family_materializes_four_rule_local_guards(
        self,
    ) -> None:
        for opcode, mutation_id in METHOD_DESCRIPTOR_SUBTYPE_MUTATIONS.items():
            with self.subTest(opcode=opcode):
                manifest, patch_text = materialize_guard_patch(
                    self.report, mutation_id, self.cpython_root
                )
                validate_guard_patch_manifest(manifest, patch=patch_text)
                self.assertEqual(manifest["opcode"], opcode)
                self.assertEqual(
                    manifest["patch_scope"],
                    "rule-local-existing-guard-predicate-replacement",
                )
                self.assertIsNone(manifest["proof_source_contract"])
                contract = manifest["reviewed_source_contract"]
                self.assertEqual(
                    contract["trust_status"],
                    "explicit-reviewed-trusted-contract",
                )
                self.assertEqual(
                    contract["kernel_proof_status"], "not-kernel-proved"
                )
                self.assertEqual(len(contract["facts"]), 3)
                self.assertEqual(
                    contract["specialized_consumer_uop"],
                    manifest["extraction_postcondition"]["fast_action_uop"],
                )
                self.assertEqual(
                    manifest["source_lowering"]["consumer_adaptations"], []
                )
                self.assertIn(
                    "-            EXIT_IF(!Py_IS_TYPE(self, "
                    "method->d_common.d_type));",
                    patch_text,
                )
                self.assertIn(
                    "+            EXIT_IF(!PyObject_TypeCheck(self, "
                    "method->d_common.d_type));",
                    patch_text,
                )

    def test_method_descriptor_reviewed_source_contract_fails_closed(
        self,
    ) -> None:
        weakened_fact = replace(
            _CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE.reviewed_source_facts[0],
            expected_file_sha256="0" * 64,
        )
        weakened = replace(
            _CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE,
            reviewed_source_facts=(
                weakened_fact,
                *_CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE.reviewed_source_facts[1:],
            ),
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "reviewed source file changed"
        ):
            _reviewed_source_contract(
                weakened, cpython_root=self.cpython_root
            )

        mutation_id = METHOD_DESCRIPTOR_SUBTYPE_MUTATIONS[
            "CALL_METHOD_DESCRIPTOR_FAST"
        ]
        manifest, patch_text = materialize_guard_patch(
            self.report, mutation_id, self.cpython_root
        )
        tampered = deepcopy(manifest)
        tampered["reviewed_source_contract"]["kernel_proof_status"] = "passed"
        tampered["materialization_id"] = _identity(
            tampered, "materialization_id"
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "reviewed trusted source contract"
        ):
            validate_guard_patch_manifest(tampered, patch=patch_text)

    def test_method_descriptor_runtime_profiles_cover_four_conventions(
        self,
    ) -> None:
        adapters = (
            _CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE,
            _CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS_SUBTYPE,
            _CALL_METHOD_DESCRIPTOR_NOARGS_SUBTYPE,
            _CALL_METHOD_DESCRIPTOR_O_SUBTYPE,
        )
        for adapter in adapters:
            with self.subTest(opcode=adapter.opcode):
                reviewed = _runtime_profile(adapter)
                self.assertEqual(reviewed.specialized_opcode, adapter.opcode)
                self.assertEqual(
                    reviewed.new_domain,
                    "descriptor-owner-subclass-receiver",
                )
                self.assertEqual(
                    reviewed.baseline_minimum_misses, "iterations"
                )
                self.assertTrue(reviewed.baseline_final_specialized)
                self.assertEqual(
                    reviewed.expected_observations["override_calls"], 0
                )

    def test_dynamic_callable_transition_family_materializes_five_guards(
        self,
    ) -> None:
        adapters = {
            "CALL_EX_NON_PY_GENERAL/python-function": (
                _CALL_EX_NON_PY_GENERAL_PYFUNCTION
            ),
            "CALL_KW_NON_PY/python-function": _CALL_KW_NON_PY_PYFUNCTION,
            "CALL_KW_NON_PY/bound-method": _CALL_KW_NON_PY_BOUND_METHOD,
            "CALL_NON_PY_GENERAL/python-function": (
                _CALL_NON_PY_GENERAL_PYFUNCTION
            ),
            "CALL_NON_PY_GENERAL/bound-method": (
                _CALL_NON_PY_GENERAL_BOUND_METHOD
            ),
        }
        for label, mutation_id in ROUTING_PREDICATE_DELETION_MUTATIONS.items():
            with self.subTest(mutation=label):
                adapter = adapters[label]
                manifest, patch_text = materialize_guard_patch(
                    self.report, mutation_id, self.cpython_root
                )
                validate_guard_patch_manifest(manifest, patch=patch_text)
                self.assertEqual(manifest["opcode"], adapter.opcode)
                self.assertEqual(
                    manifest["patch_scope"],
                    "rule-local-existing-guard-predicate-to-false",
                )
                self.assertEqual(
                    manifest["realized_predicate"]["mutated"], "false"
                )
                self.assertIn(
                    f"-            EXIT_IF({adapter.original_generated_predicate});",
                    patch_text,
                )
                self.assertIn(
                    "+            EXIT_IF(false);", patch_text
                )
                contract = manifest["reviewed_source_contract"]
                self.assertEqual(
                    contract["trust_status"],
                    "explicit-reviewed-trusted-contract",
                )
                self.assertEqual(
                    contract["kernel_proof_status"], "not-kernel-proved"
                )
                self.assertEqual(len(contract["facts"]), 2)

    def test_dynamic_callable_transition_contract_is_function_scoped(
        self,
    ) -> None:
        fact = _CALL_NON_PY_GENERAL_PYFUNCTION.reviewed_source_facts[1]
        source = (self.cpython_root / fact.source_file).read_text()
        self.assertEqual(source.count(fact.required_text), 1)
        self.assertIn("_Py_VectorCall_StackRefSteal", fact.required_text)

        ambiguous = replace(
            fact,
            required_text=(
                "    res = PyObject_Vectorcall(\n"
                "        callable_o, args_o,\n"
                "        positional_args | PY_VECTORCALL_ARGUMENTS_OFFSET,\n"
                "        kwnames_o);"
            ),
        )
        weakened = replace(
            _CALL_NON_PY_GENERAL_PYFUNCTION,
            reviewed_source_facts=(
                _CALL_NON_PY_GENERAL_PYFUNCTION.reviewed_source_facts[0],
                ambiguous,
            ),
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "reviewed source fact changed"
        ):
            _reviewed_source_contract(
                weakened, cpython_root=self.cpython_root
            )

    def test_dynamic_callable_transition_runtime_profiles_cover_routes(
        self,
    ) -> None:
        expected = {
            _CALL_EX_NON_PY_GENERAL_PYFUNCTION: (
                "opcode-transition", 0, False
            ),
            _CALL_KW_NON_PY_PYFUNCTION: ("family-counters", 0, False),
            _CALL_KW_NON_PY_BOUND_METHOD: ("family-counters", 0, False),
            _CALL_NON_PY_GENERAL_PYFUNCTION: (
                "family-counters", 4044, False
            ),
            _CALL_NON_PY_GENERAL_BOUND_METHOD: (
                "family-counters", 8088, False
            ),
        }
        for adapter, values in expected.items():
            with self.subTest(adapter=adapter.adapter_id):
                evidence_kind, baseline_hits, baseline_final = values
                reviewed = _runtime_profile(adapter)
                self.assertEqual(
                    reviewed.path_evidence_kind, evidence_kind
                )
                self.assertEqual(
                    reviewed.baseline_expected_hits, baseline_hits
                )
                self.assertEqual(
                    reviewed.baseline_final_specialized, baseline_final
                )
                self.assertEqual(reviewed.patched_expected_hits, 0)
                self.assertEqual(
                    reviewed.expected_observations,
                    {
                        "return": 2,
                        "raise": {"kind": "raise", "type": "ValueError"},
                    },
                )

    def test_call_list_append_subtype_is_rule_local_and_override_safe(
        self,
    ) -> None:
        manifest, patch_text = materialize_guard_patch(
            self.report,
            CALL_LIST_APPEND_SUBTYPE_MUTATION_ID,
            self.cpython_root,
        )
        validate_guard_patch_manifest(manifest, patch=patch_text)
        self.assertEqual(manifest["opcode"], "CALL_LIST_APPEND")
        self.assertEqual(
            manifest["patch_scope"], "rule-local-new-guard-variant"
        )
        self.assertEqual(
            manifest["realized_predicate"]["mutated"],
            "! PyList_Check ( o )",
        )
        self.assertIn("op(_GUARD_NOS_LIST_SUBTYPE", patch_text)
        self.assertIn(
            "+            _GUARD_NOS_LIST_SUBTYPE +", patch_text
        )
        self.assertNotIn(
            "-            EXIT_IF(!PyList_CheckExact(o));", patch_text
        )
        self.assertIn("_GUARD_CALLABLE_LIST_APPEND", patch_text)
        contract = manifest["reviewed_source_contract"]
        self.assertEqual(
            contract["contract_kind"],
            "reviewed-trusted-list-append-subtype-call-chain.v1",
        )
        self.assertEqual(len(contract["facts"]), 5)

        reviewed = _runtime_profile(_CALL_LIST_APPEND_SUBTYPE)
        self.assertEqual(
            reviewed.new_domain, "inherited-list-subclass-receiver"
        )
        self.assertFalse(reviewed.baseline_final_specialized)
        self.assertEqual(reviewed.baseline_minimum_misses, "iterations")
        self.assertEqual(reviewed.expected_observations["override_calls"], 1)
        self.assertEqual(
            reviewed.expected_observations["overridden_return"], "override"
        )

        weak_observations = deepcopy(reviewed.expected_observations)
        weak_observations["override_calls"] = 0
        weak = replace(
            reviewed,
            profile_id="weak-list-append-override-witness.v1",
            expected_observations=weak_observations,
        )
        adapter = replace(
            _CALL_LIST_APPEND_SUBTYPE, runtime_profile=weak.profile_id
        )
        with mock_patch.dict(_RUNTIME_PROFILES, {weak.profile_id: weak}):
            with self.assertRaisesRegex(
                GuardABEvaluationError, "preserve override routing"
            ):
                _runtime_profile(adapter)

    def test_unreviewed_family_runtime_profile_fails_closed(self) -> None:
        adapter = replace(
            _LIST_SUBSCR_INT_SUBCLASS,
            runtime_profile="unreviewed-runtime-profile:test",
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "lacks a reviewed runtime profile"
        ):
            _runtime_profile(adapter)

    def test_subscript_runtime_profile_requires_distinct_sign_witnesses(self) -> None:
        reviewed = _runtime_profile(_USTR_SUBSCR_INT_SUBCLASS)
        self.assertNotEqual(
            reviewed.expected_observations["positive_subclass"],
            reviewed.expected_observations["negative_subclass"],
        )
        observations = deepcopy(reviewed.expected_observations)
        observations["negative_subclass"] = observations["positive_subclass"]
        weak = replace(
            reviewed,
            profile_id="weak-signed-index-witnesses.v1",
            expected_observations=observations,
        )
        adapter = replace(
            _USTR_SUBSCR_INT_SUBCLASS, runtime_profile=weak.profile_id
        )
        with mock_patch.dict(_RUNTIME_PROFILES, {weak.profile_id: weak}):
            with self.assertRaisesRegex(
                GuardABEvaluationError, "distinct signed-index witnesses"
            ):
                _runtime_profile(adapter)
    def test_family_config_rejects_escaping_and_duplicate_outputs(self) -> None:

        with self.assertRaisesRegex(
            GuardABEvaluationError, "escapes the project root"
        ):
            _project_output(
                self.project_root, "../outside.json", label="manifest"
            )

        config_path = (
            self.project_root
            / "tools/cpython_specialize/guard_source_adapter_config.json"
        )
        config = json.loads(config_path.read_text())
        members = config["families"][0]["members"]
        members[1]["manifest"] = members[0]["manifest"]
        with tempfile.TemporaryDirectory(prefix="guard-family-config-") as tmp:
            tampered_config = Path(tmp) / "config.json"
            tampered_config.write_text(json.dumps(config))
            args = SimpleNamespace(
                project_root=self.project_root,
                guard_report=self.report_path,
                baseline_root=self.cpython_root,
                config=tampered_config,
                family_id="compact-int-subclass.v1",
                check=True,
            )
            with self.assertRaisesRegex(
                GuardABEvaluationError, "reuses an output path"
            ):
                with mock_patch(
                    "tools.cpython_specialize.guard_ab_evaluation."
                    "validate_guard_analysis_report",
                    side_effect=lambda report, *, project_root: (
                        portable_guard_report_errors(
                            report, project_root=project_root
                        )
                    ),
                ):
                    _materialize_family(args)


    def test_manifest_and_patch_tampering_fail_closed(self) -> None:
        changed = deepcopy(self.manifest)
        changed["patch_scope"] = "global-shared-helper-change"
        with self.assertRaisesRegex(GuardABEvaluationError, "identity mismatch"):
            validate_guard_patch_manifest(changed, patch=self.patch_text)
        with self.assertRaisesRegex(GuardABEvaluationError, "patch text hash"):
            validate_guard_patch_manifest(
                self.manifest, patch=self.patch_text + "\n"
            )
        changed_lowering = deepcopy(self.manifest)
        changed_lowering["source_lowering"]["c_exit_condition"] = "false"
        changed_lowering["materialization_id"] = _identity(
            changed_lowering, "materialization_id"
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "source lowering contract"
        ):
            validate_guard_patch_manifest(changed_lowering, patch=self.patch_text)


    def test_all_current_relaxations_are_reviewed_and_unknown_fails_closed(
        self,
    ) -> None:
        maximal_ids = {
            candidate["mutation_id"]
            for group in self.report["safe_generalization_recommendations"]
            for candidate in group["maximal_proven_relaxations"]
        }
        self.assertEqual(maximal_ids, REVIEWED_MUTATION_IDS)

        unknown_report = deepcopy(self.report)
        mutation = next(
            item
            for item in unknown_report["mutations"]
            if item["mutation_id"] == CALL_LIST_APPEND_SUBTYPE_MUTATION_ID
        )
        mutation["opcode"] = "FUTURE_UNREVIEWED_SPECIALIZATION"
        with self.assertRaisesRegex(
            GuardABEvaluationError, "no unique reviewed source-realization adapter"
        ):
            materialize_guard_patch(
                unknown_report,
                CALL_LIST_APPEND_SUBTYPE_MUTATION_ID,
                self.cpython_root,
            )

    def test_family_config_tracks_current_reviewed_mutations(self) -> None:
        config_path = (
            self.project_root
            / "tools/cpython_specialize/guard_source_adapter_config.json"
        )
        config = json.loads(config_path.read_text())
        configured_ids = [
            member["mutation_id"]
            for family in config["families"]
            for member in family["members"]
        ]
        self.assertEqual(len(configured_ids), len(set(configured_ids)))
        self.assertEqual(set(configured_ids), REVIEWED_MUTATION_IDS - {MUTATION_ID})

    def test_source_shape_drift_fails_closed(self) -> None:
        source = (self.cpython_root / "Python/bytecodes.c").read_text()
        with self.assertRaisesRegex(GuardABEvaluationError, "source shape changed"):
            _mutate_to_bool_source(
                source.replace("macro(TO_BOOL_INT)", "macro(TO_BOOL_INT_CHANGED)")
            )

    def test_list_subscript_consumer_shape_drift_fails_closed(self) -> None:
        source = (self.cpython_root / "Python/bytecodes.c").read_text()
        drifted = source.replace(
            "assert(PyLong_CheckExact(sub));\n"
            "            assert(PyList_CheckExact(list));",
            "assert(PyLong_CheckExact(sub));\n"
            "            /* new consumer behavior */\n"
            "            assert(PyList_CheckExact(list));",
            1,
        )
        with self.assertRaisesRegex(GuardABEvaluationError, "source shape changed"):
            _mutate_source(drifted, _LIST_SUBSCR_INT_SUBCLASS)

    def test_method_descriptor_guard_shape_drift_fails_closed(self) -> None:
        source = (self.cpython_root / "Python/bytecodes.c").read_text()
        drifted = source.replace(
            "EXIT_IF(total_args == 0);\n"
            "            PyObject *self = PyStackRef_AsPyObjectBorrow(\n"
            "                PyStackRef_IsNull(self_or_null) ? "
            "args[0] : self_or_null);",
            "EXIT_IF(total_args == 0);\n"
            "            /* receiver protocol changed */\n"
            "            PyObject *self = PyStackRef_AsPyObjectBorrow(\n"
            "                PyStackRef_IsNull(self_or_null) ? "
            "args[0] : self_or_null);",
            1,
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "source shape changed"
        ):
            _mutate_source(
                drifted, _CALL_METHOD_DESCRIPTOR_FAST_SUBTYPE
            )

    @staticmethod
    def _runtime(*, patched: bool) -> dict[str, object]:
        iterations = 4096
        stats = (
            {"hit": iterations, "miss": 0, "deopt": 0}
            if patched
            else {"hit": 0, "miss": iterations, "deopt": 0}
        )
        return {
            "python_version": "3.15.0b4 test",
            "implementation_cache_tag": "cpython-315",
            "build_configuration": {
                "config_args": "'--enable-pystats'",
                "py_stats": 1,
                "py_gil_disabled": 0,
            },
            "has_pystats": True,
            "warm_opnames": ["RESUME_CHECK", "TO_BOOL_INT", "RETURN_VALUE"],
            "final_opnames": ["RESUME_CHECK", "TO_BOOL_INT", "RETURN_VALUE"],
            "domain_iterations": iterations,
            "family_stats": stats,
            "observations": {
                "zero": False,
                "one": True,
                "huge_positive": True,
                "huge_negative": True,
                "int_subclass_custom_bool": False,
            },
            "timing_ns": {
                "small_exact_int": [100 + index for index in range(9)],
                "large_exact_int": [200 + index for index in range(9)],
            },
            "executable": "/tmp/patched" if patched else "/tmp/baseline",
            "executable_sha256": "b" * 64 if patched else "a" * 64,
        }

    def test_ab_report_requires_observation_and_path_transition(self) -> None:
        original = (self.cpython_root / "Python/bytecodes.c").read_text()
        changed = _mutate_to_bool_source(original)
        with tempfile.TemporaryDirectory(prefix="guard-ab-test-") as tmp:
            patched_root = Path(tmp)
            source_path = patched_root / "Python/bytecodes.c"
            source_path.parent.mkdir(parents=True)
            source_path.write_text(changed)
            runtimes = [self._runtime(patched=False), self._runtime(patched=True)]
            source = self.manifest["source"]
            realizations = [
                {
                    "source_commit": self.manifest["source_commit"],
                    "bytecodes_sha256": source["before_sha256"],
                    "generated_cases_sha256": "c" * 64,
                    "guard_uop": "_GUARD_TOS_INT",
                    "guard_predicate": "_PyLong_CheckExactAndCompact(value_o)",
                    "required_marker_counts": {"// _POP_TOP_INT": 1},
                    "forbidden_markers_absent": [],
                    "generator": "Tools/cases_generator/tier1_generator.py",
                    "required_build_step": "make regen-cases",
                },
                {
                    "source_commit": self.manifest["source_commit"],
                    "bytecodes_sha256": source["after_sha256"],
                    "generated_cases_sha256": "d" * 64,
                    "guard_uop": "_GUARD_TOS_EXACT_INT",
                    "guard_predicate": "PyLong_CheckExact(value_o)",
                    "required_marker_counts": {"// _POP_TOP_INT": 1},
                    "forbidden_markers_absent": [],
                    "generator": "Tools/cases_generator/tier1_generator.py",
                    "required_build_step": "make regen-cases",
                },
            ]
            with mock_patch(
                "tools.cpython_specialize.guard_ab_evaluation._run_runtime",
                side_effect=runtimes,
            ), mock_patch(
                "tools.cpython_specialize.guard_ab_evaluation._generated_case_provenance",
                side_effect=realizations,
            ):
                report = build_guard_ab_evaluation(
                    self.manifest,
                    baseline_root=self.cpython_root,
                    patched_root=patched_root,
                    baseline_python=Path("/tmp/baseline"),
                    patched_python=Path("/tmp/patched"),
                )
        validate_guard_ab_evaluation(report, manifest=self.manifest)
        self.assertEqual(
            report["status"], "behavior-preserved-fast-path-extended"
        )
        self.assertFalse(report["bug_classification"])

        tampered = deepcopy(report)
        tampered["path_evidence"]["patched"]["miss"] = 1
        tampered["evaluation_id"] = _identity(tampered, "evaluation_id")
        with self.assertRaisesRegex(GuardABEvaluationError, "fast-path transition"):
            validate_guard_ab_evaluation(tampered, manifest=self.manifest)

        tampered_build = deepcopy(report)
        tampered_build["build_realization"]["patched"]["guard_uop"] = (
            "_GUARD_TOS_INT"
        )
        tampered_build["evaluation_id"] = _identity(
            tampered_build, "evaluation_id"
        )
        with self.assertRaisesRegex(GuardABEvaluationError, "build realization"):
            validate_guard_ab_evaluation(tampered_build, manifest=self.manifest)

        tampered_consumer = deepcopy(report)
        tampered_consumer["build_realization"]["patched"][
            "required_marker_counts"
        ] = {"// _POP_TOP": 1}
        tampered_consumer["evaluation_id"] = _identity(
            tampered_consumer, "evaluation_id"
        )
        with self.assertRaisesRegex(
            GuardABEvaluationError, "build realization"
        ):
            validate_guard_ab_evaluation(
                tampered_consumer, manifest=self.manifest
            )

        tampered_profile = deepcopy(report)
        tampered_profile["runtimes"]["patched"]["build_configuration"][
            "py_stats"
        ] = 0
        tampered_profile["evaluation_id"] = _identity(
            tampered_profile, "evaluation_id"
        )
        with self.assertRaisesRegex(GuardABEvaluationError, "build profile"):
            validate_guard_ab_evaluation(tampered_profile, manifest=self.manifest)


if __name__ == "__main__":
    unittest.main()
