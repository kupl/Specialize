from __future__ import annotations

import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from tools.cpython_specialize.binary_extend_compcert import (
    BinaryExtendCompCertError,
    build_binary_extend_relational_clight_evidence,
    render_binary_extend_row_slice,
    validate_binary_extend_relational_clight_evidence,
)
from tools.cpython_specialize.binary_extend_construction import (
    build_binary_extend_construction_report,
)
from tools.cpython_specialize.binary_extend_construction_rocq_codegen import (
    generate_binary_extend_construction_rocq,
)
from tools.cpython_specialize.binary_extend_relational_ir import (
    build_binary_extend_relational_ir,
)
from tools.cpython_specialize.compcert_bridge import CompCertToolchain


class BinaryExtendRelationalIRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.construction = build_binary_extend_construction_report(
            cls.cpython_root
        )

    def _override(self, relative: str, transform) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = (self.cpython_root / relative).read_text(
            errors="surrogateescape"
        )
        changed = transform(source)
        self.assertNotEqual(source, changed)
        path = Path(temporary.name) / Path(relative).name
        path.write_text(changed, errors="surrogateescape")
        return path

    def _build(self, **overrides: Path):
        return build_binary_extend_relational_ir(
            self.cpython_root,
            construction_report=self.construction,
            source_overrides=overrides,
        )

    def test_current_table_is_partitioned_without_action_whitelist(self) -> None:
        relation = self._build()

        self.assertEqual(relation.row_count, 40)
        self.assertEqual(
            dict(relation.classification_counts),
            {
                "compact-bitwise": 6,
                "exact-type-shared-leaf": 6,
                "integer-count-repeat": 12,
                "mixed-float-arithmetic": 16,
            },
        )
        self.assertEqual(relation.ready_relation_count, 40)
        self.assertEqual(relation.unresolved_relation_count, 0)

        ready = tuple(
            row for row in relation.rows
            if row.status == "source-derived-ready"
        )
        exact_ready = tuple(
            row for row in ready
            if row.category == "exact-type-shared-leaf"
        )
        self.assertEqual(
            tuple((row.oparg, row.action) for row in exact_ready),
            (
                ("NB_ADD", "_PyList_Concat"),
                ("NB_ADD", "_PyTuple_Concat"),
                ("NB_ADD", "_PyBytes_Concat"),
                ("NB_INPLACE_ADD", "_PyBytes_Concat"),
                ("NB_OR", "_PyDict_Or"),
                ("NB_INPLACE_OR", "_PyDict_IOr"),
            ),
        )
        self.assertTrue(all(row.source_binding is not None for row in ready))
        self.assertTrue(all(
            row.selected_generic_leaf == row.action for row in exact_ready
        ))
        repeat_ready = tuple(
            row for row in ready if row.category == "integer-count-repeat"
        )
        self.assertEqual(len(repeat_ready), 12)
        self.assertEqual(
            {row.selected_generic_leaf for row in repeat_ready},
            {"_PyUnicode_Repeat", "_PyBytes_Repeat", "_PyTuple_Repeat"},
        )
        mixed_ready = tuple(
            row for row in ready
            if row.category == "mixed-float-arithmetic"
        )
        self.assertEqual(len(mixed_ready), 16)
        self.assertEqual(
            {row.result_boxer for row in mixed_ready},
            {"PyFloat_FromDouble"},
        )
        self.assertEqual(
            {row.guard_operand_kinds for row in mixed_ready},
            {
                ("exact-float", "exact-compact-long"),
                ("exact-compact-long", "exact-float"),
            },
        )
        bitwise_ready = tuple(
            row for row in ready if row.category == "compact-bitwise"
        )
        self.assertEqual(len(bitwise_ready), 6)
        self.assertEqual(
            {row.semantic_operation for row in bitwise_ready},
            {"bitwise-and", "bitwise-xor", "bitwise-or"},
        )
        dict_or = next(
            row for row in relation.rows if row.action == "_PyDict_Or"
        )
        self.assertEqual(dict_or.status, "source-derived-ready")
        self.assertIn(
            "leading-Py_NotImplemented-branch-unreachable",
            dict_or.normalization_obligations,
        )
        relation.validate()

    def test_construction_input_has_no_manual_action_contract(self) -> None:
        rendered = generate_binary_extend_construction_rocq(
            self.construction
        )

        self.assertNotIn("installed_action_contract", rendered)
        self.assertIn("installed_fast_completions", rendered)
        self.assertIn("installed_generic_completions", rendered)
        self.assertIn("action_relational_contract", rendered)

    def test_sequence_leaf_mutation_fails_only_affected_rows_closed(self) -> None:
        baseline = self._build()
        override = self._override(
            "Objects/bytesobject.c",
            lambda source: source.replace(
                "_PyBytes_Concat,       /*sq_concat*/",
                "_PyTuple_Concat,       /*sq_concat*/",
                1,
            ),
        )
        changed = self._build(**{"Objects/bytesobject.c": override})

        self.assertNotEqual(
            baseline.semantic_sha256,
            changed.semantic_sha256,
        )
        ready_actions = tuple(
            row.action for row in changed.rows
            if row.status == "source-derived-ready"
            and row.category == "exact-type-shared-leaf"
        )
        self.assertEqual(
            ready_actions,
            (
                "_PyList_Concat",
                "_PyTuple_Concat",
                "_PyDict_Or",
                "_PyDict_IOr",
            ),
        )
        affected = tuple(
            row for row in changed.rows if row.action == "_PyBytes_Concat"
        )
        self.assertEqual(len(affected), 2)
        self.assertTrue(all(row.status == "unresolved" for row in affected))
        self.assertTrue(all(
            "descriptor action differs" in (row.diagnostic or "")
            for row in affected
        ))

    def test_live_numeric_slot_blocks_sequence_shortcut(self) -> None:
        override = self._override(
            "Objects/bytesobject.c",
            lambda source: source.replace(
                "    0,              /*nb_add*/",
                "    _PyBytes_Concat, /*nb_add*/",
                1,
            ),
        )
        changed = self._build(**{"Objects/bytesobject.c": override})

        affected = tuple(
            row for row in changed.rows
            if row.oparg == "NB_ADD" and row.action == "_PyBytes_Concat"
        )
        self.assertEqual(len(affected), 1)
        self.assertEqual(affected[0].status, "unresolved")
        self.assertIn("live numeric slot", affected[0].diagnostic or "")
        self.assertIsNone(affected[0].source_binding)

    def test_repeat_slot_mutation_fails_affected_routes_closed(self) -> None:
        override = self._override(
            "Objects/bytesobject.c",
            lambda source: source.replace(
                "_PyBytes_Repeat,    /*sq_repeat*/",
                "_PyTuple_Repeat,    /*sq_repeat*/",
                1,
            ),
        )
        changed = self._build(**{"Objects/bytesobject.c": override})

        affected = tuple(
            row for row in changed.rows
            if row.category == "integer-count-repeat"
            and "bytes" in row.action
        )
        self.assertEqual(len(affected), 4)
        self.assertTrue(all(row.status == "unresolved" for row in affected))
        self.assertTrue(all(
            "fast repeat leaf differs" in (row.diagnostic or "")
            for row in affected
        ))
        self.assertEqual(changed.ready_relation_count, 36)

    def test_float_method_operator_mutation_fails_selected_rows_closed(
        self,
    ) -> None:
        override = self._override(
            "Objects/floatobject.c",
            lambda source: source.replace("a = a + b;", "a = a - b;", 1),
        )
        changed = self._build(**{"Objects/floatobject.c": override})

        affected = tuple(
            row for row in changed.rows
            if row.category == "mixed-float-arithmetic"
            and row.semantic_operation == "add"
        )
        self.assertEqual(len(affected), 4)
        self.assertTrue(all(row.status == "unresolved" for row in affected))
        self.assertTrue(all(
            "float number method changed" in (row.diagnostic or "")
            for row in affected
        ))
        self.assertEqual(changed.ready_relation_count, 36)

    def test_division_guard_mutation_fails_division_rows_closed(self) -> None:
        override = self._override(
            "Python/specialize.c",
            lambda source: source.replace(
                "float_compactlong_guard(lhs, rhs) && !_PyLong_IsZero((PyLongObject*)rhs)",
                "float_compactlong_guard(lhs, rhs)",
                1,
            ),
        )
        changed = self._build(**{"Python/specialize.c": override})

        affected = tuple(
            row for row in changed.rows
            if row.category == "mixed-float-arithmetic"
            and row.guard == "nonzero_float_compactlong_guard"
        )
        self.assertEqual(len(affected), 2)
        self.assertTrue(all(row.status == "unresolved" for row in affected))
        self.assertTrue(all(
            "nonzero premise" in (row.diagnostic or "")
            for row in affected
        ))
        self.assertEqual(changed.ready_relation_count, 38)

    def test_bitwise_action_operator_mutation_fails_selected_rows_closed(
        self,
    ) -> None:
        override = self._override(
            "Python/specialize.c",
            lambda source: source.replace(
                "BITWISE_LONGS_ACTION(compactlongs_or, |)",
                "BITWISE_LONGS_ACTION(compactlongs_or, ^)",
                1,
            ),
        )
        changed = self._build(**{"Python/specialize.c": override})

        affected = tuple(
            row for row in changed.rows
            if row.action == "compactlongs_or"
        )
        self.assertEqual(len(affected), 2)
        self.assertTrue(all(row.status == "unresolved" for row in affected))
        self.assertTrue(all(
            "slot disagrees" in (row.diagnostic or "") for row in affected
        ))
        self.assertEqual(changed.ready_relation_count, 38)

    def test_generic_bitwise_operator_mutation_fails_selected_rows_closed(
        self,
    ) -> None:
        override = self._override(
            "Objects/longobject.c",
            lambda source: source.replace(
                "medium_value(x) | medium_value(y));",
                "medium_value(x) ^ medium_value(y));",
                1,
            ),
        )
        changed = self._build(**{"Objects/longobject.c": override})

        affected = tuple(
            row for row in changed.rows if row.action == "compactlongs_or"
        )
        self.assertEqual(len(affected), 2)
        self.assertTrue(all(row.status == "unresolved" for row in affected))
        self.assertTrue(all(
            "generic compact bitwise branch changed"
            in (row.diagnostic or "")
            for row in affected
        ))
        self.assertEqual(changed.ready_relation_count, 38)

    def test_exact_type_flag_mutation_reopens_notimplemented_frontier(
        self,
    ) -> None:
        override = self._override(
            "Objects/dictobject.c",
            lambda source: source.replace(
                "Py_TPFLAGS_BASETYPE | Py_TPFLAGS_DICT_SUBCLASS |",
                "Py_TPFLAGS_BASETYPE |",
                1,
            ),
        )
        changed = self._build(**{"Objects/dictobject.c": override})

        dict_or = next(
            row for row in changed.rows if row.action == "_PyDict_Or"
        )
        dict_ior = next(
            row for row in changed.rows if row.action == "_PyDict_IOr"
        )
        self.assertEqual(dict_or.status, "unresolved")
        self.assertIn("does not source-entail", dict_or.diagnostic or "")
        self.assertEqual(dict_ior.status, "source-derived-ready")
        self.assertEqual(changed.ready_relation_count, 39)

    def test_exact_installer_mutation_fails_all_exact_rows_closed(self) -> None:
        override = self._override(
            "Python/specialize.c",
            lambda source: source.replace(
                "Py_TYPE(lhs) == d->lhs_type && Py_TYPE(rhs) == d->rhs_type",
                "Py_TYPE(lhs) != d->lhs_type && Py_TYPE(rhs) == d->rhs_type",
                1,
            ),
        )
        changed = self._build(**{"Python/specialize.c": override})

        exact_rows = tuple(
            row for row in changed.rows
            if row.category in {
                "exact-type-shared-leaf",
                "integer-count-repeat",
            }
        )
        self.assertEqual(len(exact_rows), 18)
        self.assertTrue(all(row.status == "unresolved" for row in exact_rows))
        self.assertTrue(all(
            "installer condition changed" in (row.diagnostic or "")
            for row in exact_rows
        ))
        self.assertEqual(changed.ready_relation_count, 22)

    def test_ready_row_slice_keeps_shared_leaf_opaque(self) -> None:
        relation = self._build()
        row = next(
            item for item in relation.rows
            if item.relation_kind
            == "guard-selected-exact-type-sequence-shared-c-leaf"
        )
        rendered = render_binary_extend_row_slice(row)

        self.assertIn(
            f"extern PyObject *{row.action}",
            rendered,
        )
        self.assertEqual(rendered.count(f"return {row.action}(left, right);"), 2)
        self.assertNotIn("PyListObject", rendered)
        self.assertNotIn("list_concat", rendered)

    def test_mixed_float_slice_keeps_only_shared_boxer_opaque(self) -> None:
        relation = self._build()
        row = next(
            item for item in relation.rows
            if item.relation_kind
            == "guard-selected-mixed-float-c-payload-shared-boxer"
        )
        rendered = render_binary_extend_row_slice(row)

        self.assertIn("extern PyObject *PyFloat_FromDouble", rendered)
        self.assertEqual(rendered.count("return PyFloat_FromDouble("), 2)
        self.assertNotIn(row.action + "(", rendered)
        self.assertNotIn((row.selected_generic_leaf or "") + "(", rendered)

    def test_bitwise_slice_uses_source_normalized_observation_boxer(
        self,
    ) -> None:
        relation = self._build()
        row = next(
            item for item in relation.rows
            if item.relation_kind
            == "guard-selected-compact-bitwise-c-payload-equivalent-boxers"
        )
        rendered = render_binary_extend_row_slice(row)

        self.assertIn(
            "extern PyObject *_CRIS_PyLong_FromSignedWord_Observation",
            rendered,
        )
        self.assertEqual(
            rendered.count(
                "return _CRIS_PyLong_FromSignedWord_Observation("
            ),
            2,
        )
        self.assertNotIn("PyLong_FromSsize_t(", rendered)
        self.assertNotIn("_PyLong_FromSTwoDigits(", rendered)

    def test_ready_rows_receive_kernel_checked_clight_certificates(self) -> None:
        default_switch = Path("/tmp/cris-compcert-switch/_opam/bin")
        clightgen = Path(os.environ.get(
            "COMPCERT_CLIGHTGEN",
            default_switch / "clightgen",
        ))
        coqc = Path(os.environ.get(
            "COMPCERT_COQC",
            default_switch / "coqc",
        ))
        if not clightgen.is_file() or not coqc.is_file():
            self.skipTest("CompCert/Rocq test switch is unavailable")
        toolchain = CompCertToolchain.discover(
            clightgen=clightgen,
            coqc=coqc,
        )
        relation = self._build()
        repository = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as temporary:
            evidence = build_binary_extend_relational_clight_evidence(
                project_root=repository,
                relational_ir=relation,
                output_dir=Path(temporary),
                toolchain=toolchain,
            )

        self.assertEqual(
            evidence.status,
            "complete-row-clight-observation-kernel-checked",
        )
        self.assertEqual(evidence.checked_row_count, 40)
        self.assertEqual(evidence.unresolved_row_count, 0)
        self.assertTrue(evidence.contract_derivation_ready)
        self.assertEqual(
            evidence.rocq_aggregate_module,
            "BinaryExtendAllRowsCertificate",
        )
        self.assertEqual(
            evidence.rocq_aggregate_theorem,
            "all_descriptor_rows_execution_agreement",
        )
        self.assertEqual(
            evidence.rocq_projected_aggregate_theorem,
            "all_descriptor_rows_projected_observation_agreement",
        )
        self.assertIsNotNone(evidence.rocq_aggregate_certificate_sha256)
        self.assertEqual(
            tuple(item.row_index for item in evidence.certificates),
            tuple(range(40)),
        )
        validate_binary_extend_relational_clight_evidence(
            evidence,
            relational_ir=relation,
        )

        understated = replace(
            evidence,
            contract_derivation_ready=False,
        )
        understated = replace(
            understated,
            evidence_id=understated.expected_evidence_id(),
        )
        with self.assertRaisesRegex(
            BinaryExtendCompCertError,
            "overstated",
        ):
            validate_binary_extend_relational_clight_evidence(understated)


if __name__ == "__main__":
    unittest.main()
