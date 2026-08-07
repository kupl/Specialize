from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VerificationFailureRegion:
    """A compiled witness delimiting where the refinement theorem fails.

    This is verification metadata, not a CPython bug classification.
    """

    opcode: str
    reason: str
    report_file: str
    rocq_certificate: str
    counterexample_theorem: str
    missing_source_guard: str | None


KNOWN_VERIFICATION_FAILURE_REGIONS: dict[str, VerificationFailureRegion] = {
    "CALL_EX_PY": VerificationFailureRegion(
        opcode="CALL_EX_PY",
        reason=(
            "the extracted guard admits recursion_remaining = 0; generic "
            "inline entry observes _Py_EnterRecursivePy/RecursionError while "
            "the specialized _PUSH_FRAME path has no recursion check"
        ),
        report_file=(
            "tools/cpython_specialize/generated/"
            "CPython315CallExConstruction.json"
        ),
        rocq_certificate=(
            "sequential/cpython_call/generated/"
            "CallExConstructionExtracted.v"
        ),
        counterexample_theorem=(
            "CallExConstructionExtracted."
            "source_call_ex_py_refinement_failure_region"
        ),
        missing_source_guard="_CHECK_RECURSION_REMAINING",
    ),
    "CALL_KW_BOUND_METHOD": VerificationFailureRegion(
        opcode="CALL_KW_BOUND_METHOD",
        reason=(
            "the extracted guard admits recursion_remaining = 0; generic "
            "inline entry observes _Py_EnterRecursivePy/RecursionError while "
            "the specialized _PUSH_FRAME path has no recursion check"
        ),
        report_file=(
            "tools/cpython_specialize/generated/"
            "CPython315CallKwBoundMethodConstruction.json"
        ),
        rocq_certificate=(
            "sequential/cpython_call/generated/"
            "CallKwBoundMethodConstructionExtracted.v"
        ),
        counterexample_theorem=(
            "CallKwBoundMethodConstructionExtracted."
            "source_call_kw_bound_method_refinement_refuted"
        ),
        missing_source_guard="_CHECK_RECURSION_REMAINING",
    ),
}


def known_verification_failure_region(
    opcode: str,
) -> VerificationFailureRegion | None:
    return KNOWN_VERIFICATION_FAILURE_REGIONS.get(opcode)
