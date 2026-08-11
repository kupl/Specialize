from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.extractor import (
    analyze_cpython_source_file,
    extract_from_session,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import (
    MatchStatus,
    generic_operation_evidence,
    match_rule,
)


class CompactIntActionPreconditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        cls.cpython_root = Path(
            os.environ.get(
                "CPYTHON_ROOT", repository.parent / "cpython-3.15.0b4"
            )
        )
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.source = (
            cls.cpython_root / "Python" / "bytecodes.c"
        ).read_text()
        cls.installations = build_installation_report(cls.cpython_root)

    def _mutated_rule(self, old: str, new: str):
        start = self.source.index("pure op(_BINARY_OP_ADD_INT")
        end = self.source.index("pure op(_BINARY_OP_SUBTRACT_INT", start)
        body = self.source[start:end]
        self.assertEqual(body.count(old), 1)
        mutated_body = body.replace(old, new)
        mutated_source = self.source[:start] + mutated_body + self.source[end:]
        with tempfile.TemporaryDirectory(
            prefix="action-precondition-mutation-"
        ) as temporary:
            bytecodes = Path(temporary) / "bytecodes.c"
            bytecodes.write_text(mutated_source)
            session = analyze_cpython_source_file(
                self.cpython_root, bytecodes
            )
            return extract_from_session(session, "BINARY_OP_ADD_INT")

    def _match_status(self, rule) -> MatchStatus:
        evidence = generic_operation_evidence(rule, self.installations)
        return match_rule(rule, evidence).status

    def test_original_assertions_select_compact_int_template(self) -> None:
        rule = self._mutated_rule(
            "assert(PyLong_CheckExact(left_o));",
            "assert(PyLong_CheckExact(left_o));",
        )
        self.assertEqual(self._match_status(rule), MatchStatus.UNIQUE)

    def test_deleted_assert_fails_closed(self) -> None:
        rule = self._mutated_rule(
            "            assert(PyLong_CheckExact(left_o));\n",
            "",
        )
        self.assertEqual(len(rule.fast_action.preconditions), 2)
        self.assertEqual(self._match_status(rule), MatchStatus.UNSUPPORTED)

    def test_changed_assert_predicate_fails_closed(self) -> None:
        rule = self._mutated_rule(
            "assert(PyLong_CheckExact(left_o));",
            "assert(PyLong_Check(left_o));",
        )
        self.assertEqual(
            rule.fast_action.preconditions[0].semantic_kind, "unresolved"
        )
        self.assertEqual(self._match_status(rule), MatchStatus.UNSUPPORTED)

    def test_changed_alias_fails_closed(self) -> None:
        rule = self._mutated_rule(
            "PyObject *left_o = PyStackRef_AsPyObjectBorrow(left);",
            "PyObject *left_o = PyStackRef_AsPyObjectBorrow(right);",
        )
        self.assertEqual(
            rule.fast_action.preconditions[0].stack_offsets, (0,)
        )
        self.assertEqual(self._match_status(rule), MatchStatus.UNSUPPORTED)

    def test_added_assert_fails_closed(self) -> None:
        original = "assert(PyLong_CheckExact(left_o));"
        rule = self._mutated_rule(
            original,
            original + "\n            assert(left_o != NULL);",
        )
        self.assertEqual(len(rule.fast_action.preconditions), 4)
        self.assertEqual(
            rule.fast_action.preconditions[1].semantic_kind, "unresolved"
        )
        self.assertEqual(self._match_status(rule), MatchStatus.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()
