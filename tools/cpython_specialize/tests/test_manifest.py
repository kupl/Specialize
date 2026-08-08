from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.templates.manifest import _implementation_hash


class ImplementationHashTests(unittest.TestCase):
    def test_generated_outputs_do_not_invalidate_the_implementation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="implementation-hash-") as tmp:
            root = Path(tmp)
            python_root = root / "tools/cpython_specialize"
            generated_python = python_root / "generated/runtime/witness.py"
            generated_rocq = root / "sequential/example/generated/Witness.v"
            artifact_rocq = root / "sequential/example/Proof__artifact_deadbeef.v"
            source_python = python_root / "analyzer.py"
            source_rocq = root / "sequential/example/Proof.v"

            for path, content in (
                (generated_python, "print('generated one')\n"),
                (generated_rocq, "Definition generated := 1.\n"),
                (artifact_rocq, "Definition artifact := 1.\n"),
                (source_python, "VALUE = 1\n"),
                (source_rocq, "Definition proof_source := 1.\n"),
                (root / "Makefile", "all:\n\t@true\n"),
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)

            baseline = _implementation_hash(root)
            generated_python.write_text("print('generated two')\n")
            generated_rocq.write_text("Definition generated := 2.\n")
            artifact_rocq.write_text("Definition artifact := 2.\n")
            self.assertEqual(_implementation_hash(root), baseline)

            source_python.write_text("VALUE = 2\n")
            after_python_change = _implementation_hash(root)
            self.assertNotEqual(after_python_change, baseline)

            source_rocq.write_text("Definition proof_source := 2.\n")
            self.assertNotEqual(_implementation_hash(root), after_python_change)


if __name__ == "__main__":
    unittest.main()
