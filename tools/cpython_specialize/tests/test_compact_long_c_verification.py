from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.cpython_specialize.compact_long_c_verification import (
    COMPACT_LONG_HELPERS,
    CompactLongCVerificationError,
    build_compact_long_c_verification_report,
    validate_compact_long_c_verification_report,
)


LONGOBJECT = """
#define medium_value(x) ((stwodigits)_PyLong_CompactValue(x))

static PyStackRef
medium_from_stwodigits(stwodigits x)
{
    if (IS_SMALL_INT(x)) { return get_small_int(x); }
    if (!is_medium_int(x)) { return PyStackRef_NULL; }
    _PyLong_SetSignAndDigitCount(v, x < 0 ? -1 : 1, 1);
    v->long_value.ob_digit[0] = abs_x;
    return PyStackRef_FromPyObjectStealMortal((PyObject *)v);
}

PyStackRef
_PyCompactLong_Add(PyLongObject *a, PyLongObject *b)
{
    assert(_PyLong_BothAreCompact(a, b));
    stwodigits v = medium_value(a) + medium_value(b);
    return medium_from_stwodigits(v);
}

PyStackRef
_PyCompactLong_Subtract(PyLongObject *a, PyLongObject *b)
{
    assert(_PyLong_BothAreCompact(a, b));
    stwodigits v = medium_value(a) - medium_value(b);
    return medium_from_stwodigits(v);
}

PyStackRef
_PyCompactLong_Multiply(PyLongObject *a, PyLongObject *b)
{
    assert(_PyLong_BothAreCompact(a, b));
    stwodigits v = medium_value(a) * medium_value(b);
    return medium_from_stwodigits(v);
}
"""

ROCQ = """
Theorem add_denotes_mathematical_operation : True. Proof. exact I. Qed.
Theorem add_fits_stwodigits : True. Proof. exact I. Qed.
Theorem subtract_denotes_mathematical_operation : True. Proof. exact I. Qed.
Theorem subtract_fits_stwodigits : True. Proof. exact I. Qed.
Theorem multiply_denotes_mathematical_operation : True. Proof. exact I. Qed.
Theorem multiply_fits_stwodigits : True. Proof. exact I. Qed.
"""

LEGACY_ADD = """
static PyLongObject *
long_add(PyLongObject *a, PyLongObject *b)
{
    if (_PyLong_BothAreCompact(a, b)) {
        return _PyLong_FromSTwoDigits(medium_value(a) + medium_value(b));
    }
    if (_PyLong_IsNegative(a)) {
        return x_sub(b, a);
    }
    return x_add(a, b);
}

PyObject *
_PyLong_Add(PyLongObject *a, PyLongObject *b)
{
    return (PyObject *)long_add(a, b);
}
"""


@unittest.skipUnless(
    shutil.which("clang") or shutil.which("gcc"),
    "a C syntax checker is required",
)
class CompactLongCVerificationTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, Path]:
        cpython = root / "cpython"
        project = root / "project"
        (cpython / "Objects").mkdir(parents=True)
        (cpython / "Include/cpython").mkdir(parents=True)
        (project / "sequential/cpython_common").mkdir(parents=True)
        (cpython / "Objects/longobject.c").write_text(LONGOBJECT)
        (cpython / "Include/cpython/longintrepr.h").write_text(
            "#if PYLONG_BITS_IN_DIGIT == 30\n"
            "typedef int64_t stwodigits;\n"
            "#elif PYLONG_BITS_IN_DIGIT == 15\n"
            "typedef int32_t stwodigits;\n"
            "#endif\n"
        )
        (cpython / "pyconfig.h").write_text(
            "#define PYLONG_BITS_IN_DIGIT 30\n"
        )
        (cpython / "Include/pyport.h").write_text("/* fixture */\n")
        (
            project / "sequential/cpython_common/CompactLongCArithmetic.v"
        ).write_text(ROCQ)
        return cpython, project

    def test_builds_three_source_bound_receipts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython, project = self._fixture(Path(temporary))
            report = build_compact_long_c_verification_report(cpython, project)
            self.assertEqual(report.status, "passed")
            self.assertEqual(report.verified_helper_count, 3)
            self.assertEqual(
                {receipt.helper for receipt in report.receipts},
                set(COMPACT_LONG_HELPERS),
            )
            validate_compact_long_c_verification_report(
                report, cpython_root=cpython, project_root=project
            )

    def test_changed_helper_operator_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython, project = self._fixture(Path(temporary))
            source = cpython / "Objects/longobject.c"
            source.write_text(
                source.read_text().replace(
                    "medium_value(a) + medium_value(b)",
                    "medium_value(a) - medium_value(b)",
                    1,
                )
            )
            with self.assertRaisesRegex(
                CompactLongCVerificationError, "verified compact arithmetic"
            ):
                build_compact_long_c_verification_report(cpython, project)

    def test_changed_stwodigits_type_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython, project = self._fixture(Path(temporary))
            representation = cpython / "Include/cpython/longintrepr.h"
            representation.write_text(
                representation.read_text().replace(
                    "typedef int64_t stwodigits;",
                    "typedef int32_t stwodigits;",
                    1,
                )
            )
            with self.assertRaisesRegex(
                CompactLongCVerificationError, "signed int64_t"
            ):
                build_compact_long_c_verification_report(cpython, project)

    def test_tampered_receipt_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython, project = self._fixture(Path(temporary))
            report = build_compact_long_c_verification_report(cpython, project)
            changed = replace(
                report.receipts[0], source_body_sha256="0" * 64
            )
            tampered = replace(
                report, receipts=(changed, *report.receipts[1:])
            )
            with self.assertRaisesRegex(
                CompactLongCVerificationError, "invalid or duplicate"
            ):
                validate_compact_long_c_verification_report(
                    tampered, cpython_root=cpython, project_root=project
                )

    def test_real_314_legacy_dispatches_are_source_bound(self) -> None:
        repository = Path(__file__).resolve().parents[4]
        cpython = repository / "cpython-fresh-3.14-8ece4da"
        project = repository / "CRIS-examples"
        if not cpython.is_dir():
            self.skipTest("clean CPython 3.14 source is unavailable")
        helpers = ("_PyLong_Add", "_PyLong_Multiply", "_PyLong_Subtract")
        report = build_compact_long_c_verification_report(
            cpython, project, helpers
        )
        self.assertEqual(report.requested_helpers, tuple(sorted(helpers)))
        self.assertTrue(
            all(
                receipt.verification_mode
                == "source-dispatch+kernel-compact-subpath"
                and receipt.source_dependencies
                and receipt.frontier_contracts
                for receipt in report.receipts
            )
        )
        validate_compact_long_c_verification_report(
            report, cpython_root=cpython, project_root=project
        )

    def test_legacy_dispatch_operator_change_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cpython, project = self._fixture(Path(temporary))
            source = cpython / "Objects/longobject.c"
            source.write_text(source.read_text() + LEGACY_ADD)
            report = build_compact_long_c_verification_report(
                cpython, project, ("_PyLong_Add",)
            )
            self.assertEqual(
                report.receipts[0].verification_mode,
                "source-dispatch+kernel-compact-subpath",
            )
            source.write_text(
                source.read_text().replace(
                    "medium_value(a) + medium_value(b)",
                    "medium_value(a) - medium_value(b)",
                    2,
                )
            )
            with self.assertRaisesRegex(
                CompactLongCVerificationError,
                "legacy arithmetic dispatch changed",
            ):
                build_compact_long_c_verification_report(
                    cpython, project, ("_PyLong_Add",)
                )


if __name__ == "__main__":
    unittest.main()
