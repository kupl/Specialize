from __future__ import annotations

import ast
from pathlib import Path
import unittest


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def _imported_modules(path: Path) -> tuple[str, ...]:
    tree = ast.parse(path.read_text(), filename=str(path))
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.append(node.module)
    return tuple(modules)


class ProductionProofIsolationTests(unittest.TestCase):
    def test_structural_prover_cannot_import_legacy_name_dispatch(self) -> None:
        production_modules = (
            PACKAGE_ROOT / "rocq_codegen.py",
            *sorted((PACKAGE_ROOT / "templates").rglob("*.py")),
        )
        offenders = {
            str(path.relative_to(PACKAGE_ROOT)): module
            for path in production_modules
            for module in _imported_modules(path)
            if module.endswith("legacy_rocq_codegen")
        }
        self.assertEqual(offenders, {})

    def test_core_codegen_exports_no_opcode_name_registry(self) -> None:
        tree = ast.parse((PACKAGE_ROOT / "rocq_codegen.py").read_text())
        forbidden = {
            "ROCQ_BACKENDS",
            "generate_rocq",
            "generate_legacy_rocq",
            "has_rocq_backend",
            "has_legacy_rocq_backend",
            "registered_backends",
            "registered_legacy_backends",
        }
        definitions = {
            node.name
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        }
        assignments = {
            target.id
            for node in tree.body
            if isinstance(node, (ast.Assign, ast.AnnAssign))
            for target in (
                node.targets if isinstance(node, ast.Assign) else (node.target,)
            )
            if isinstance(target, ast.Name)
        }
        self.assertEqual(forbidden & (definitions | assignments), set())

    def test_legacy_registry_is_explicitly_named(self) -> None:
        from tools.cpython_specialize.legacy_rocq_codegen import (
            LEGACY_ROCQ_BACKENDS,
            registered_legacy_backends,
        )

        self.assertEqual(
            registered_legacy_backends(), tuple(sorted(LEGACY_ROCQ_BACKENDS))
        )
        self.assertNotEqual(registered_legacy_backends(), ())


if __name__ == "__main__":
    unittest.main()
