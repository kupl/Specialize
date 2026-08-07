from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


class HeldoutVersionInvalidationProtocolTests(unittest.TestCase):
    def test_direct_interpreter_clear_is_extracted_without_wrapper(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-3.14-8ece4da"
        cpython_root = Path(os.environ.get("CPYTHON_FRESH_ROOT", default))
        if not cpython_root.is_dir():
            self.skipTest(f"fresh CPython checkout not found: {cpython_root}")

        program = textwrap.dedent(
            """
            import json
            import sys
            from pathlib import Path

            from tools.cpython_specialize.version_invalidation import (
                build_type_invalidation_report,
                build_version_invalidation_report,
            )

            root = Path(sys.argv[1])
            type_report = build_type_invalidation_report(root)
            report = build_version_invalidation_report(root)
            function = report.function_invalidation
            assert type_report.type_invalidation == report.type_invalidation
            assert function.clear_protocol == "direct-interpreter-clear"
            assert function.synchronized_clear_function == "func_clear_version"
            assert function.delegated_clear_calls
            assert all(len(call.arguments) == 2 for call in function.delegated_clear_calls)
            assert "func_clear" in {item.function for item in function.mutators}
            print(json.dumps({"mutators": len(function.mutators)}))
            """
        )
        result = subprocess.run(
            [sys.executable, "-c", program, str(cpython_root)],
            cwd=repository,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(json.loads(result.stdout)["mutators"], 8)


if __name__ == "__main__":
    unittest.main()
