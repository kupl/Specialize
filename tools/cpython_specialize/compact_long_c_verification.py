"""Source-bound C verification for CPython compact-long arithmetic helpers.

This is deliberately narrower than a whole-program C semantics.  It checks
that the selected CPython tree implements each compact helper as the expected
three-statement C fragment, checks the active C representation (30-bit digits
and signed 64-bit ``stwodigits``), asks the host C compiler to type-check the
corresponding expression, and binds it to a kernel-checked Rocq theorem that
proves absence of signed overflow for every compact input.

Object decoding, allocation, and ``medium_from_stwodigits`` result encoding
remain an explicit trusted boundary; they are not relabelled as verified.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


COMPACT_LONG_C_VERIFICATION_SCHEMA_VERSION = 1
REMAINING_COMPACT_LONG_BOUNDARY = (
    "trusted:medium_value+medium_from_stwodigits/"
    "object-representation-allocation-and-null-exit"
)


class CompactLongCVerificationError(ValueError):
    pass


@dataclass(frozen=True)
class CompactLongCVerificationReceipt:
    schema_version: int
    receipt_id: str
    helper: str
    operation: str
    c_operator: str
    source_file: str
    source_start_line: int
    source_end_line: int
    source_body_sha256: str
    representation_file: str
    representation_sha256: str
    pyconfig_sha256: str
    pyport_sha256: str
    digit_bits: int
    stwodigits_c_type: str
    c_syntax_checker: str
    c_syntax_check_status: str
    rocq_source: str
    rocq_source_sha256: str
    rocq_arithmetic_theorem: str
    rocq_no_overflow_theorem: str
    remaining_trusted_boundary: str

    def identity_payload(self) -> dict[str, object]:
        payload = asdict(self)
        del payload["receipt_id"]
        return payload

    def expected_receipt_id(self) -> str:
        return _sha256_text(_canonical_json(self.identity_payload()))

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class CompactLongCVerificationReport:
    schema_version: int
    status: str
    receipts: tuple[CompactLongCVerificationReceipt, ...]
    verified_helper_count: int
    remaining_trusted_boundaries: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    def receipt_for(
        self, helper: str, operation: str
    ) -> CompactLongCVerificationReceipt:
        validate_compact_long_c_verification_identity(self)
        matches = tuple(
            receipt
            for receipt in self.receipts
            if receipt.helper == helper and receipt.operation == operation
        )
        if len(matches) != 1:
            raise CompactLongCVerificationError(
                f"C verification receipt is not unique for {helper}/{operation}"
            )
        return matches[0]


_HELPERS = {
    "_PyCompactLong_Add": (
        "add",
        "+",
        "CompactLongCArithmetic.add_denotes_mathematical_operation",
        "CompactLongCArithmetic.add_fits_stwodigits",
    ),
    "_PyCompactLong_Subtract": (
        "subtract",
        "-",
        "CompactLongCArithmetic.subtract_denotes_mathematical_operation",
        "CompactLongCArithmetic.subtract_fits_stwodigits",
    ),
    "_PyCompactLong_Multiply": (
        "multiply",
        "*",
        "CompactLongCArithmetic.multiply_denotes_mathematical_operation",
        "CompactLongCArithmetic.multiply_fits_stwodigits",
    ),
}

COMPACT_LONG_HELPERS = tuple(_HELPERS)


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_compact_long_c_verification_identity(
    report: CompactLongCVerificationReport,
) -> None:
    """Validate the immutable, path-independent part of a report.

    Contract construction calls this check even when handed an in-memory
    report by another caller.  A stale or edited receipt can therefore never
    be used to shrink a trusted helper boundary.
    """

    if (
        report.schema_version != COMPACT_LONG_C_VERIFICATION_SCHEMA_VERSION
        or report.status != "passed"
        or report.verified_helper_count != len(_HELPERS)
        or len(report.receipts) != len(_HELPERS)
        or report.remaining_trusted_boundaries
        != (REMAINING_COMPACT_LONG_BOUNDARY,)
    ):
        raise CompactLongCVerificationError("C verification report is incomplete")
    seen: set[tuple[str, str]] = set()
    for receipt in report.receipts:
        key = (receipt.helper, receipt.operation)
        expected = _HELPERS.get(receipt.helper)
        if (
            expected is None
            or expected[0] != receipt.operation
            or expected[1] != receipt.c_operator
            or expected[2] != receipt.rocq_arithmetic_theorem
            or expected[3] != receipt.rocq_no_overflow_theorem
            or receipt.schema_version
            != COMPACT_LONG_C_VERIFICATION_SCHEMA_VERSION
            or receipt.digit_bits != 30
            or receipt.stwodigits_c_type != "int64_t"
            or receipt.c_syntax_check_status != "passed"
            or receipt.remaining_trusted_boundary
            != REMAINING_COMPACT_LONG_BOUNDARY
        ):
            raise CompactLongCVerificationError(
                f"unknown or incomplete C verification receipt: {key}"
            )
        if key in seen or receipt.receipt_id != receipt.expected_receipt_id():
            raise CompactLongCVerificationError(
                f"invalid or duplicate C verification receipt: {key}"
            )
        seen.add(key)


def _strip_c_comments(source: str) -> str:
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.DOTALL)


def _normalized_c(source: str) -> str:
    return re.sub(r"\s+", "", _strip_c_comments(source))


def _function_fragment(source: str, name: str) -> tuple[str, int, int]:
    match = re.search(rf"\b{re.escape(name)}\s*\([^;{{]*\)\s*{{", source)
    if match is None:
        raise CompactLongCVerificationError(f"C helper is missing: {name}")
    opening = source.find("{", match.start())
    depth = 0
    index = opening
    state = "code"
    while index < len(source):
        char = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if state == "code":
            if char == "/" and following == "*":
                state = "block-comment"
                index += 2
                continue
            if char == "/" and following == "/":
                state = "line-comment"
                index += 2
                continue
            if char == '"':
                state = "string"
            elif char == "'":
                state = "character"
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    fragment = source[opening : index + 1]
                    return (
                        fragment,
                        source.count("\n", 0, opening) + 1,
                        source.count("\n", 0, index) + 1,
                    )
        elif state == "block-comment" and char == "*" and following == "/":
            state = "code"
            index += 2
            continue
        elif state == "line-comment" and char == "\n":
            state = "code"
        elif state in {"string", "character"}:
            quote = '"' if state == "string" else "'"
            if char == "\\":
                index += 2
                continue
            if char == quote:
                state = "code"
        index += 1
    raise CompactLongCVerificationError(f"unterminated C helper: {name}")


def _compiler_check(operator: str) -> str:
    compiler = shutil.which("clang") or shutil.which("gcc")
    if compiler is None:
        raise CompactLongCVerificationError("no C syntax checker is available")
    program = f"""
#include <stdint.h>
#include <limits.h>
typedef int64_t stwodigits;
_Static_assert(sizeof(stwodigits) * CHAR_BIT == 64, "stwodigits width");
stwodigits checked(stwodigits a, stwodigits b) {{
    stwodigits v = a {operator} b;
    return v;
}}
"""
    command = [
        compiler,
        "-x",
        "c",
        "-std=c11",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-fsyntax-only",
        "-",
    ]
    try:
        result = subprocess.run(
            command,
            input=program,
            text=True,
            capture_output=True,
            check=True,
        )
        version = subprocess.run(
            [compiler, "--version"],
            text=True,
            capture_output=True,
            check=True,
        ).stdout.splitlines()[0]
    except subprocess.CalledProcessError as error:
        raise CompactLongCVerificationError(
            "C arithmetic syntax check failed: "
            + (error.stderr or str(error)).strip()
        ) from error
    except OSError as error:
        raise CompactLongCVerificationError(
            f"C arithmetic syntax check failed: {error}"
        ) from error
    if result.stderr:
        raise CompactLongCVerificationError(
            "C arithmetic syntax checker emitted diagnostics"
        )
    return version


def build_compact_long_c_verification_report(
    cpython_root: Path,
    project_root: Path,
) -> CompactLongCVerificationReport:
    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    longobject = cpython_root / "Objects/longobject.c"
    representation = cpython_root / "Include/cpython/longintrepr.h"
    pyconfig = cpython_root / "pyconfig.h"
    pyport = cpython_root / "Include/pyport.h"
    rocq_source = (
        project_root / "sequential/cpython_common/CompactLongCArithmetic.v"
    )
    for path in (longobject, representation, pyconfig, pyport, rocq_source):
        if not path.is_file():
            raise CompactLongCVerificationError(
                f"C verification input is missing: {path}"
            )

    long_source = longobject.read_text()
    representation_source = representation.read_text()
    pyconfig_source = pyconfig.read_text()
    pyport_source = pyport.read_text()
    rocq_text = rocq_source.read_text()
    configured_30 = re.search(
        r"^#define\s+PYLONG_BITS_IN_DIGIT\s+30\s*$",
        pyconfig_source,
        re.MULTILINE,
    ) is not None
    defaulted_30 = (
        "/* #undef PYLONG_BITS_IN_DIGIT */" in pyconfig_source
        and re.search(
            r"#ifndef\s+PYLONG_BITS_IN_DIGIT\s*\n"
            r"#define\s+PYLONG_BITS_IN_DIGIT\s+30",
            pyport_source,
        )
        is not None
    )
    if not (configured_30 or defaulted_30):
        raise CompactLongCVerificationError(
            "selected CPython is not a 30-bit PyLong digit build"
        )
    thirty_bit_branch = re.search(
        r"#if\s+PYLONG_BITS_IN_DIGIT\s*==\s*30(.*?)#elif",
        representation_source,
        re.DOTALL,
    )
    if thirty_bit_branch is None or not re.search(
        r"typedef\s+int64_t\s+stwodigits\s*;",
        thirty_bit_branch.group(1),
    ):
        raise CompactLongCVerificationError(
            "30-bit PyLong stwodigits is not signed int64_t"
        )
    if "#define medium_value(x) ((stwodigits)_PyLong_CompactValue(x))" not in long_source:
        raise CompactLongCVerificationError("medium_value decoding boundary changed")
    medium_body, _, _ = _function_fragment(long_source, "medium_from_stwodigits")
    required_medium_fragments = (
        "if(IS_SMALL_INT(x))",
        "if(!is_medium_int(x))",
        "returnPyStackRef_NULL;",
        "_PyLong_SetSignAndDigitCount(v,x<0?-1:1,1);",
        "v->long_value.ob_digit[0]=abs_x;",
        "returnPyStackRef_FromPyObjectStealMortal((PyObject*)v);",
    )
    normalized_medium = _normalized_c(medium_body)
    if any(item not in normalized_medium for item in required_medium_fragments):
        raise CompactLongCVerificationError(
            "medium_from_stwodigits representation boundary changed"
        )

    receipts: list[CompactLongCVerificationReceipt] = []
    rocq_relative = "sequential/cpython_common/CompactLongCArithmetic.v"
    rocq_hash = _sha256_file(rocq_source)
    for helper, (
        operation,
        operator,
        arithmetic_theorem,
        no_overflow_theorem,
    ) in _HELPERS.items():
        body, start_line, end_line = _function_fragment(long_source, helper)
        expected = _normalized_c(
            """{
              assert(_PyLong_BothAreCompact(a, b));
              stwodigits v = medium_value(a) OP medium_value(b);
              return medium_from_stwodigits(v);
            }""".replace("OP", operator)
        )
        if _normalized_c(body) != expected:
            raise CompactLongCVerificationError(
                f"{helper} is no longer the verified compact arithmetic fragment"
            )
        for theorem in (arithmetic_theorem, no_overflow_theorem):
            basename = theorem.rpartition(".")[-1]
            if not re.search(rf"\bTheorem\s+{re.escape(basename)}\s*:", rocq_text):
                raise CompactLongCVerificationError(
                    f"Rocq C arithmetic theorem is missing: {theorem}"
                )
        receipt = CompactLongCVerificationReceipt(
            schema_version=COMPACT_LONG_C_VERIFICATION_SCHEMA_VERSION,
            receipt_id="",
            helper=helper,
            operation=operation,
            c_operator=operator,
            source_file="Objects/longobject.c",
            source_start_line=start_line,
            source_end_line=end_line,
            source_body_sha256=_sha256_text(body),
            representation_file="Include/cpython/longintrepr.h",
            representation_sha256=_sha256_file(representation),
            pyconfig_sha256=_sha256_file(pyconfig),
            pyport_sha256=_sha256_file(pyport),
            digit_bits=30,
            stwodigits_c_type="int64_t",
            c_syntax_checker=_compiler_check(operator),
            c_syntax_check_status="passed",
            rocq_source=rocq_relative,
            rocq_source_sha256=rocq_hash,
            rocq_arithmetic_theorem=arithmetic_theorem,
            rocq_no_overflow_theorem=no_overflow_theorem,
            remaining_trusted_boundary=REMAINING_COMPACT_LONG_BOUNDARY,
        )
        receipts.append(replace(receipt, receipt_id=receipt.expected_receipt_id()))
    report = CompactLongCVerificationReport(
        schema_version=COMPACT_LONG_C_VERIFICATION_SCHEMA_VERSION,
        status="passed",
        receipts=tuple(receipts),
        verified_helper_count=len(receipts),
        remaining_trusted_boundaries=(REMAINING_COMPACT_LONG_BOUNDARY,),
    )
    validate_compact_long_c_verification_report(
        report, cpython_root=cpython_root, project_root=project_root
    )
    return report


def validate_compact_long_c_verification_report(
    report: CompactLongCVerificationReport,
    *,
    cpython_root: Path,
    project_root: Path,
) -> None:
    validate_compact_long_c_verification_identity(report)
    for receipt in report.receipts:
        source = cpython_root / receipt.source_file
        body, start, end = _function_fragment(source.read_text(), receipt.helper)
        if (
            receipt.source_body_sha256 != _sha256_text(body)
            or receipt.source_start_line != start
            or receipt.source_end_line != end
            or receipt.representation_sha256
            != _sha256_file(cpython_root / receipt.representation_file)
            or receipt.pyconfig_sha256 != _sha256_file(cpython_root / "pyconfig.h")
            or receipt.pyport_sha256
            != _sha256_file(cpython_root / "Include/pyport.h")
            or receipt.rocq_source_sha256
            != _sha256_file(project_root / receipt.rocq_source)
            or receipt.c_syntax_check_status != "passed"
            or receipt.remaining_trusted_boundary
            != REMAINING_COMPACT_LONG_BOUNDARY
        ):
            raise CompactLongCVerificationError(
                f"stale C verification receipt: {receipt.helper}"
            )
