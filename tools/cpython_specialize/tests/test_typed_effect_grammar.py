from __future__ import annotations

import ast
from dataclasses import replace
import inspect
from pathlib import Path
from types import SimpleNamespace
import unittest

from tools.cpython_specialize.templates import typed_effect_grammar
from tools.cpython_specialize.templates.typed_effect_grammar import (
    TYPED_EFFECT_PRODUCTIONS,
)
from tools.cpython_specialize.templates.renderer_terminal_catalog import (
    registered_renderer_terminals,
)
from tools.cpython_specialize.templates.normalize import (
    NormalizedPart,
    NormalizedSlot,
)
from tools.cpython_specialize.templates.typed_layout_grammar import (
    parse_typed_layout,
)


class TypedEffectGrammarTests(unittest.TestCase):
    def test_three_productions_replace_leaf_profile_search(self) -> None:
        self.assertEqual(len(TYPED_EFFECT_PRODUCTIONS), 3)
        self.assertEqual(
            {item.adapter_kind for item in TYPED_EFFECT_PRODUCTIONS},
            {"helper-contract", "structural", "direct"},
        )
        self.assertEqual(
            [item.precedence for item in TYPED_EFFECT_PRODUCTIONS],
            [300, 200, 100],
        )
        self.assertEqual(
            len({item.semantic_sha256 for item in TYPED_EFFECT_PRODUCTIONS}),
            3,
        )
        terminals = registered_renderer_terminals()
        self.assertEqual(len(terminals), 49)
        self.assertEqual(
            {
                production: sum(
                    item.production == production for item in terminals
                )
                for production in {
                    "helper-contract",
                    "direct",
                    "structural",
                }
            },
            {"helper-contract": 2, "direct": 11, "structural": 36},
        )
        stored = Path(
            "tools/cpython_specialize/templates/renderer_terminals.json"
        ).read_text()
        self.assertNotIn("legacy_layout_payload", stored)
        self.assertNotIn("guard_predicates", stored)
        self.assertNotIn("action_features", stored)
        self.assertNotIn("runtime_effects", stored)

    def test_grammar_has_no_leaf_registry_or_family_matcher_import(self) -> None:
        source = inspect.getsource(typed_effect_grammar)
        tree = ast.parse(source)
        imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        imports.update(
            node.module or ""
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
        )
        self.assertFalse(
            any(
                name.endswith(".registry")
                or name.endswith(".matcher")
                or ".families" in name
                for name in imports
            ),
            imports,
        )

    def test_family_sources_define_no_leaf_extraction_profiles(self) -> None:
        family_root = Path(
            "tools/cpython_specialize/templates/families"
        )
        offenders = []
        for path in sorted(family_root.glob("*.py")):
            tree = ast.parse(path.read_text(), filename=str(path))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "ExtractionAdapterSpec"
                ):
                    offenders.append(f"{path}:{node.lineno}")
        self.assertEqual(offenders, [])

        registry_source = Path(
            "tools/cpython_specialize/templates/registry.py"
        ).read_text()
        self.assertNotIn(".families", registry_source)
        for module in (
            "direct_adapter_synthesis.py",
            "structural_adapter_synthesis.py",
        ):
            source = Path(
                "tools/cpython_specialize/templates", module
            ).read_text()
            self.assertNotIn("validate_extraction_adapter", source)
            self.assertNotIn("extraction_adapter_bindings", source)
            self.assertNotIn("from .matcher", source)

    def test_production_identity_is_content_bound(self) -> None:
        production = TYPED_EFFECT_PRODUCTIONS[0]
        changed = replace(production, precedence=production.precedence - 1)
        self.assertNotEqual(
            changed.with_identity().semantic_sha256,
            production.semantic_sha256,
        )

    def test_layout_grammar_checks_roles_and_ownership_without_family_names(
        self,
    ) -> None:
        peek = NormalizedSlot("", True, True)
        owned = NormalizedSlot("", False, True)
        parts = (
            NormalizedPart(
                "uop", "guard:0", (), (peek,), (peek,), (), None
            ),
            NormalizedPart(
                "skip", "inline-cache-skip", (), (), (), (), 1
            ),
            NormalizedPart(
                "uop", "action", (), (owned,), (owned,), (), None
            ),
        )
        action = SimpleNamespace(
            kind="uop",
            semantic_boundary="direct-uop",
            input_arity=1,
            output_arity=1,
            output_origins=("fresh-result",),
        )
        guards = (SimpleNamespace(stack_offsets=(0,)),)
        rule = SimpleNamespace(parts=parts, action=action, guards=guards)
        result = parse_typed_layout(rule)  # type: ignore[arg-type]
        self.assertEqual(result.status, "ready")
        assert result.layout is not None

        malformed = SimpleNamespace(
            parts=(
                *parts,
                NormalizedPart(
                    "uop",
                    "cleanup-pop",
                    (),
                    (peek,),
                    (),
                    (),
                    None,
                ),
            ),
            action=action,
            guards=guards,
        )
        rejected = parse_typed_layout(malformed)  # type: ignore[arg-type]
        self.assertEqual(rejected.status, "rejected")
        self.assertTrue(
            any("consuming one-slot cleanup" in item for item in rejected.diagnostics)
        )

    def test_layout_grammar_source_has_no_family_or_renderer_dispatch(self) -> None:
        source = Path(
            "tools/cpython_specialize/templates/typed_layout_grammar.py"
        ).read_text()
        self.assertNotIn(".families", source)
        self.assertNotIn("renderer_terminal", source)
        self.assertNotIn("rule.family", source)
        self.assertNotIn("rule.opcode", source)

    def test_production_renderers_do_not_rematch_legacy_family_profiles(
        self,
    ) -> None:
        sources = (
            Path("tools/cpython_specialize/rocq_codegen.py").read_text(),
            Path(
                "tools/cpython_specialize/contains_op_rule_rocq_codegen.py"
            ).read_text(),
        )
        forbidden = {
            "match_contains_op",
            "match_control_transfer",
            "match_iterator",
            "match_load_super_attr",
        }
        calls = {
            node.func.id
            for source in sources
            for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in forbidden
        }
        self.assertEqual(calls, set())
        for source in sources:
            self.assertNotIn("materialize_renderer_witness", source)


if __name__ == "__main__":
    unittest.main()
