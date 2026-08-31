from __future__ import annotations

from contextlib import redirect_stderr
from io import StringIO
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools.cpython_specialize.templates.cli import (
    _compact_long_helpers_in_selection,
    _reviewed_int_helpers_in_selection,
    main as template_cli_main,
)


class CompactLongCLISelectionTests(unittest.TestCase):
    @staticmethod
    def _rule(helper: str) -> SimpleNamespace:
        return SimpleNamespace(fast_action=SimpleNamespace(helper=helper))

    def test_exact_int_helpers_do_not_request_compact_verification(self) -> None:
        helpers = {
            "BINARY_OP_ADD_INT": "_PyLong_Add",
            "BINARY_OP_MULTIPLY_INT": "_PyLong_Multiply",
            "BINARY_OP_SUBTRACT_INT": "_PyLong_Subtract",
        }
        with patch(
            "tools.cpython_specialize.templates.cli.extract_from_session",
            side_effect=lambda _session, opcode: self._rule(helpers[opcode]),
        ):
            self.assertEqual(
                _compact_long_helpers_in_selection(
                    SimpleNamespace(), tuple(helpers)
                ),
                (),
            )
            self.assertEqual(
                _reviewed_int_helpers_in_selection(
                    SimpleNamespace(), tuple(helpers)
                ),
                tuple(sorted(helpers.values())),
            )

    def test_compact_helpers_request_source_verification(self) -> None:
        helpers = {
            "BINARY_OP_ADD_INT": "_PyCompactLong_Add",
            "BINARY_OP_MULTIPLY_INT": "_PyCompactLong_Multiply",
            "BINARY_OP_SUBTRACT_INT": "_PyCompactLong_Subtract",
        }
        with patch(
            "tools.cpython_specialize.templates.cli.extract_from_session",
            side_effect=lambda _session, opcode: self._rule(helpers[opcode]),
        ):
            self.assertEqual(
                _compact_long_helpers_in_selection(
                    SimpleNamespace(), tuple(helpers)
                ),
                tuple(sorted(helpers.values())),
            )
            self.assertEqual(
                _reviewed_int_helpers_in_selection(
                    SimpleNamespace(), tuple(helpers)
                ),
                tuple(sorted(helpers.values())),
            )

    def test_unrelated_opcode_does_not_trigger_compact_verification(self) -> None:
        with patch(
            "tools.cpython_specialize.templates.cli.extract_from_session"
        ) as extract:
            self.assertEqual(
                _compact_long_helpers_in_selection(
                    SimpleNamespace(), ("TO_BOOL_INT",)
                ),
                (),
            )
            extract.assert_not_called()

    def test_required_helper_compcert_mode_needs_a_toolchain(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stderr = StringIO()
            with (
                patch.dict(
                    os.environ,
                    {"COMPCERT_CLIGHTGEN": "", "COMPCERT_COQC": ""},
                ),
                redirect_stderr(stderr),
            ):
                result = template_cli_main([
                    "--cpython-root", str(root / "missing-cpython"),
                    "--opcode", "BINARY_OP_ADD_INT",
                    "--proof-plan-out", str(root / "plans.json"),
                    "--report-out", str(root / "report.json"),
                    "--rocq-root", str(root),
                    "--require-compcert-for-helper-actions",
                ])
            self.assertEqual(result, 2)
            self.assertIn("needs a CompCert toolchain", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
