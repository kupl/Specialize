from __future__ import annotations

import unittest

from tools.cpython_specialize.templates.semantic_atoms import (
    SemanticAtomKind,
    atomic_contract,
    bind_semantic_atoms,
    bind_semantic_atoms_from_scoped_catalog,
    semantic_atom,
)


class SemanticAtomTests(unittest.TestCase):
    def _facts(self):
        return (
            semantic_atom(
                SemanticAtomKind.GUARD,
                "exact-int",
                origin="source",
                parameters=(("offsets", "(0,)"),),
            ),
            semantic_atom(
                SemanticAtomKind.ACTION_PRIMITIVE,
                "add",
                origin="source",
                parameters=(("value-domain", "exact-int"),),
            ),
            semantic_atom(
                SemanticAtomKind.STACK,
                "binary-consuming-action",
                origin="source",
            ),
        )

    def _contracts(self):
        return tuple(
            atomic_contract(
                atom,
                parent_contract_id="test.add.v1",
                provenance_sha256="a" * 64,
                ordinal=index,
            )
            for index, atom in enumerate(self._facts())
        )

    def test_composition_is_order_independent(self) -> None:
        first = bind_semantic_atoms(
            self._facts(),
            self._contracts(),
            proof_effect_ir_sha256="b" * 64,
        )
        second = bind_semantic_atoms(
            tuple(reversed(self._facts())),
            tuple(reversed(self._contracts())),
            proof_effect_ir_sha256="b" * 64,
        )
        self.assertEqual(first.status, "ready")
        self.assertEqual(second.status, "ready")
        assert first.binding_ir is not None
        assert second.binding_ir is not None
        self.assertEqual(
            first.binding_ir.semantic_sha256,
            second.binding_ir.semantic_sha256,
        )

    def test_missing_required_atom_fails_closed(self) -> None:
        result = bind_semantic_atoms(
            self._facts()[:-1],
            self._contracts(),
            proof_effect_ir_sha256="b" * 64,
        )
        self.assertEqual(result.status, "rejected")
        self.assertIsNone(result.binding_ir)
        self.assertTrue(
            any("required semantic atom" in item for item in result.diagnostics)
        )

    def test_unreviewed_extracted_atom_fails_closed(self) -> None:
        extra = semantic_atom(
            SemanticAtomKind.RUNTIME_EFFECT,
            "observable-exception",
            origin="source",
        )
        result = bind_semantic_atoms(
            self._facts() + (extra,),
            self._contracts(),
            proof_effect_ir_sha256="b" * 64,
        )
        self.assertEqual(result.status, "rejected")
        self.assertTrue(
            any("unreviewed extracted semantic atom" in item
                for item in result.diagnostics)
        )

    def test_multiplicity_is_checked(self) -> None:
        duplicate_guard = self._facts()[0]
        result = bind_semantic_atoms(
            self._facts() + (duplicate_guard,),
            self._contracts(),
            proof_effect_ir_sha256="b" * 64,
        )
        self.assertEqual(result.status, "rejected")

    def test_scoped_catalog_reuses_atoms_but_rejects_unknown_meanings(self) -> None:
        duplicate_guard = self._facts()[0]
        ready = bind_semantic_atoms_from_scoped_catalog(
            self._facts() + (duplicate_guard,),
            self._contracts(),
            proof_effect_ir_sha256="b" * 64,
            scope_id="test.relational-scope.v1",
        )
        self.assertEqual(ready.status, "ready")
        assert ready.binding_ir is not None
        self.assertEqual(len(ready.binding_ir.bindings), 4)

        unknown = semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            "unknown-action",
            origin="source",
        )
        rejected = bind_semantic_atoms_from_scoped_catalog(
            self._facts() + (unknown,),
            self._contracts(),
            proof_effect_ir_sha256="b" * 64,
            scope_id="test.relational-scope.v1",
        )
        self.assertEqual(rejected.status, "rejected")
        self.assertTrue(
            any(
                "unreviewed extracted semantic atom in relational scope"
                in item
                for item in rejected.diagnostics
            )
        )


if __name__ == "__main__":
    unittest.main()
