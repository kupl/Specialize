from __future__ import annotations

import inspect
import json
from pathlib import Path
import unittest
from dataclasses import replace

from tools.cpython_specialize.atomic_contract_catalog import (
    AtomicContractCatalog,
    AtomicContractCatalogError,
    materialize_atomic_instances,
)
from tools.cpython_specialize.reviewed_atomic_catalog import (
    DEFAULT_ATOMIC_CONTRACT_CATALOG,
)
from tools.cpython_specialize.templates.renderer_terminal_catalog import (
    registered_renderer_terminals,
)
from tools.cpython_specialize.templates.semantic_capability import (
    load_semantic_capability_scopes,
)
from tools.cpython_specialize.source_effect_ir import (
    AtomicContract,
    SourceEffect,
    SourceEffectError,
    _atomic_contract_for_call,
    _atomic_contract_for_noncall,
    extend_source_primitive_catalog,
)


class CommonAtomicContractCatalogTests(unittest.TestCase):
    def test_catalog_is_parameterized_into_typed_schemas(self) -> None:
        catalog = DEFAULT_ATOMIC_CONTRACT_CATALOG
        self.assertEqual(len(catalog.entries), 1185)
        self.assertEqual(len(catalog.instances), len(catalog.entries))
        self.assertEqual(len(catalog.semantic_schemas), 27)
        self.assertLess(
            len(catalog.semantic_schemas), len(catalog.entries) // 20
        )
        self.assertTrue(
            all(
                slot.name and slot.value_kind
                for schema in catalog.semantic_schemas
                for slot in schema.parameter_slots
            )
        )
        stored = json.loads(
            Path(
                "tools/cpython_specialize/reviewed_atomic_catalog.json"
            ).read_text()
        )
        self.assertNotIn("entries", stored)
        self.assertEqual(len(stored["semantic_schemas"]), 27)
        self.assertEqual(len(stored["instances"]), 1185)
        self.assertEqual(len(stored["semantic_capability_scopes"]), 44)

    def test_one_catalog_validates_and_covers_all_three_consumers(self) -> None:
        catalog = DEFAULT_ATOMIC_CONTRACT_CATALOG
        self.assertIsInstance(catalog, AtomicContractCatalog)
        catalog.validate()
        self.assertTrue(any(entry.source_spellings for entry in catalog.entries))
        self.assertTrue(any(entry.source_bindings for entry in catalog.entries))
        scopes = {scope for entry in catalog.entries for scope in entry.scopes}
        typed = load_semantic_capability_scopes()
        typed_ids = {scope.scope_id for scope in typed}
        self.assertEqual(scopes - {"source-effect"}, typed_ids)
        self.assertTrue(any(scope.profile_kind == "call" for scope in typed))
        self.assertTrue(
            any(scope.profile_kind == "pure-float" for scope in typed)
        )
        renderer_ids = {
            terminal.terminal_id for terminal in registered_renderer_terminals()
        }
        self.assertFalse(scopes & renderer_ids)

    def test_shared_atom_is_stored_once_with_merged_scopes(self) -> None:
        entries = tuple(
            entry
            for entry in DEFAULT_ATOMIC_CONTRACT_CATALOG.entries
            if entry.semantic_kind == "deopt"
            and entry.semantic_id == "generic-target"
            and not entry.parameters
        )
        self.assertEqual(len(entries), 1)
        scopes = entries[0].scopes
        by_id = {
            scope.scope_id: scope for scope in load_semantic_capability_scopes()
        }
        profiles = {by_id[scope].profile_kind for scope in scopes}
        self.assertIn("call", profiles)
        self.assertIn("pure-float", profiles)

    def test_source_calls_and_structural_evidence_use_catalog_entries(self) -> None:
        call = _atomic_contract_for_call("FT_ATOMIC_LOAD_PTR")
        self.assertIsNotNone(call)
        assert call is not None
        self.assertEqual(call.contract_id, "atomic-load")
        noncall = _atomic_contract_for_noncall(
            SourceEffect(
                kind="install",
                ordinal=0,
                source_line=1,
                subject="opcode",
            )
        )
        self.assertIsNotNone(noncall)
        assert noncall is not None
        self.assertEqual(noncall.contract_id, "opcode-install")
        self.assertNotIn("AtomicContract(", inspect.getsource(_atomic_contract_for_noncall))

    def test_source_extension_returns_a_common_catalog(self) -> None:
        extended = extend_source_primitive_catalog({
            "renamed_helper": AtomicContract(
                "synthetic-pure-helper",
                "pure",
                False,
                "test-reviewed synthetic pure helper",
            )
        })
        self.assertIsInstance(extended, AtomicContractCatalog)
        self.assertNotEqual(
            extended.semantic_sha256,
            DEFAULT_ATOMIC_CONTRACT_CATALOG.semantic_sha256,
        )
        contract = _atomic_contract_for_call("renamed_helper", extended)
        self.assertIsNotNone(contract)
        assert contract is not None
        self.assertEqual(contract.contract_id, "synthetic-pure-helper")

    def test_duplicate_semantic_key_is_rejected(self) -> None:
        catalog = DEFAULT_ATOMIC_CONTRACT_CATALOG
        duplicate = replace(
            catalog.entries[0],
            contract_id="conflicting.contract.v1",
            semantic_sha256="",
        ).with_identity()
        broken = replace(
            catalog,
            entries=(*catalog.entries, duplicate),
            semantic_sha256="",
        ).with_identity()
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "duplicate atomic semantic key"
        ):
            broken.validate()

    def test_entry_and_catalog_identity_tampering_fail_closed(self) -> None:
        catalog = DEFAULT_ATOMIC_CONTRACT_CATALOG
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "atomic catalog identity drift"
        ):
            replace(catalog, semantic_sha256="0" * 64).validate()

        tampered_entry = replace(
            catalog.entries[0], semantic_sha256="0" * 64
        )
        raw = replace(
            catalog,
            entries=(tampered_entry, *catalog.entries[1:]),
            semantic_sha256="",
        )
        forged_top_hash = raw.with_identity().semantic_sha256
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "atomic entry identity drift"
        ):
            replace(raw, semantic_sha256=forged_top_hash).validate()

        tampered_schema = replace(
            catalog.semantic_schemas[0], semantic_sha256="0" * 64
        )
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "atomic semantic schema drift"
        ):
            replace(
                catalog,
                semantic_schemas=(
                    tampered_schema,
                    *catalog.semantic_schemas[1:],
                ),
            ).validate()

        tampered_instance = replace(
            catalog.instances[0], instance_sha256="0" * 64
        )
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "atomic contract instance drift"
        ):
            replace(
                catalog,
                instances=(tampered_instance, *catalog.instances[1:]),
            ).validate()

    def test_schema_argument_types_fail_closed(self) -> None:
        catalog = DEFAULT_ATOMIC_CONTRACT_CATALOG
        boolean_index = next(
            index
            for index, schema in enumerate(catalog.semantic_schemas)
            if any(
                slot.value_kind == "boolean"
                for slot in schema.parameter_slots
            )
        )
        schema = catalog.semantic_schemas[boolean_index]
        instance_index = next(
            index
            for index, instance in enumerate(catalog.instances)
            if instance.schema_id == schema.schema_id
        )
        instance = catalog.instances[instance_index]
        argument_index = next(
            index
            for index, slot in enumerate(schema.parameter_slots)
            if slot.value_kind == "boolean"
        )
        arguments = list(instance.arguments)
        arguments[argument_index] = "truth"
        malformed = replace(
            instance,
            arguments=tuple(arguments),
            instance_sha256="",
        ).with_identity()
        instances = list(catalog.instances)
        instances[instance_index] = malformed
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "invalid atomic schema argument"
        ):
            materialize_atomic_instances(
                catalog.semantic_schemas, tuple(instances)
            )

    def test_unknown_parameter_kind_fails_closed(self) -> None:
        entry = replace(
            DEFAULT_ATOMIC_CONTRACT_CATALOG.entries[0],
            parameters=(("unreviewed-parameter", "value"),),
            semantic_sha256="",
        ).with_identity()
        with self.assertRaisesRegex(
            AtomicContractCatalogError, "untyped parameters"
        ):
            replace(
                DEFAULT_ATOMIC_CONTRACT_CATALOG,
                entries=(entry,),
                semantic_sha256="",
            ).with_identity()

    def test_unknown_source_primitive_remains_unreviewed(self) -> None:
        self.assertIsNone(
            DEFAULT_ATOMIC_CONTRACT_CATALOG.resolve_source(
                "Unknown_New_CPython_Primitive"
            )
        )

    def test_current_operand_spellings_share_one_reviewed_meaning(self) -> None:
        entries = tuple(
            DEFAULT_ATOMIC_CONTRACT_CATALOG.resolve_source(spelling)
            for spelling in (
                "CURRENT_OPERAND0",
                "CURRENT_OPERAND0_16",
                "CURRENT_OPERAND0_32",
            )
        )
        self.assertTrue(all(entry is not None for entry in entries))
        self.assertEqual(len({entry.contract_id for entry in entries if entry}), 1)
        self.assertEqual(
            {entry.semantic_id for entry in entries if entry},
            {"instruction-operand-read"},
        )

    def test_legacy_source_spellings_keep_their_observation_boundary(self) -> None:
        expected = {
            "PyStackRef_FromPyObjectImmortal": "stackref-ownership",
            "_Py_IsImmortal": "runtime-state-predicate",
            "_PyVarObject_CAST": "checked-representation-projection",
        }
        for spelling, semantic_id in expected.items():
            with self.subTest(spelling=spelling):
                entry = DEFAULT_ATOMIC_CONTRACT_CATALOG.resolve_source(spelling)
                self.assertIsNotNone(entry)
                assert entry is not None
                self.assertEqual(entry.semantic_id, semantic_id)

        hash_entry = DEFAULT_ATOMIC_CONTRACT_CATALOG.resolve_source(
            "_PyObject_HashFast"
        )
        self.assertIsNotNone(hash_entry)
        assert hash_entry is not None
        self.assertEqual(hash_entry.semantic_id, "object-hash-dispatch")
        self.assertEqual(hash_entry.effect_kind, "protocol-dispatch")
        self.assertTrue(hash_entry.observable)

    def test_missing_source_binding_fails_closed(self) -> None:
        catalog = DEFAULT_ATOMIC_CONTRACT_CATALOG
        incomplete = replace(
            catalog,
            entries=tuple(
                entry
                for entry in catalog.entries
                if "source.noncall.opcode-install"
                not in entry.source_bindings
            ),
            semantic_sha256="",
        ).with_identity()
        incomplete.validate()
        with self.assertRaisesRegex(
            SourceEffectError, "unreviewed source evidence binding"
        ):
            _atomic_contract_for_noncall(
                SourceEffect(
                    kind="install",
                    ordinal=0,
                    source_line=1,
                    subject="opcode",
                ),
                incomplete,
            )


if __name__ == "__main__":
    unittest.main()
