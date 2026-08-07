from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    _cache_layout,
    _function_body,
    _op_body,
    _render,
    _significant,
)
from .call_kw_construction import (
    CallKwConstructionReport,
    CallKwTargets,
    ExecutionEvidence,
    GenericRecursionEvidence,
    InstallationPath,
    InstallerEvidence,
    InvalidationEvidence,
    VerificationResult,
    _validate_python_installer_protocol,
    _invalidation_evidence,
    _require,
    _source_line,
    validate_call_kw_rule,
)
from .extractor import (
    ExtractionError,
    ExtractionSession,
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from .installations import build_installation_report


CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION = 1

FRAME_CONTRACT = (
    "matching function versions preserve default Python vectorcall and the "
    "eventual _PyEvalFramePushAndInit outcome"
)
NON_PYTHON_CONTRACT = (
    "with monitoring inactive, raw keyword vectorcall and the generic "
    "instrumentation-aware keyword vectorcall have the same result or "
    "Python exception"
)
NON_PYTHON_CONSUMING_CONTRACT = (
    "with monitoring inactive, converting keyword-call stackrefs to borrowed "
    "PyObject arguments, calling PyObject_Vectorcall, closing kwnames, cleaning "
    "the temporary argument array, and decrefing consumed inputs has the same "
    "result or Python exception as generic keyword vectorcall"
)
KWNAMES_CONTRACT = (
    "the bytecode verifier supplies an exact tuple kwnames operand whose "
    "size does not exceed the supplied argument count"
)
PROFILE_CONTRACT = (
    "reference ownership, allocation failure, free-threaded mode, "
    "tracing/profiling, Tier 2/JIT, signals, and C stack exhaustion remain "
    "outside the current profile"
)


class _SerializableReport:
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PythonFrameCallKwConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    installer_source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation: InstallationPath
    generic_recursion: GenericRecursionEvidence
    execution: ExecutionEvidence
    invalidation: InvalidationEvidence
    verification_result: VerificationResult
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class BoundMethodCallKwConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    installer_source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation: InstallationPath
    generic_recursion: GenericRecursionEvidence
    execution: ExecutionEvidence
    invalidation: InvalidationEvidence
    verification_result: VerificationResult
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class NonPythonCallKwConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    installer_source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    installation: InstallationPath
    execution: ExecutionEvidence
    verification_result: VerificationResult
    remaining_trusted_contracts: tuple[str, ...]


def _session(
    cpython_root: Path,
    required: tuple[str, ...],
    *,
    bytecodes_source: Path | None = None,
) -> ExtractionSession:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    for relative in required:
        if not (session.cpython_root / relative).is_file():
            raise ExtractionError(f"missing CALL_KW capability source: {relative}")
    return session


def _tokens(
    session: ExtractionSession,
    relative: str,
    source: Path | None = None,
) -> list[Any]:
    path = session.cpython_root / relative if source is None else source.resolve()
    if not path.is_file():
        raise ExtractionError(f"missing CALL_KW capability source: {path}")
    lexer = session.analyzer.lexer
    return _significant(
        lexer.tokenize(path.read_text(), filename=str(path)), lexer
    )


def _cache(
    session: ExtractionSession, layout_source: Path | None = None
) -> tuple[tuple[CacheField, ...], int]:
    layout, size = _cache_layout(
        _tokens(
            session,
            "Include/internal/pycore_code.h",
            layout_source,
        ),
        "_PyCallCache",
    )
    if tuple(
        (field.name, field.c_type, field.offset, field.size) for field in layout
    ) != (
        ("counter", "_Py_BackoffCounter", 0, 1),
        ("func_version", "uint16_t", 1, 2),
    ) or size != 3:
        raise CacheConstructionError("_PyCallCache layout changed")
    return layout, size


def _target_for_role(installation_report: Any, role: str) -> str:
    targets: list[str] = []
    for site in installation_report.sites:
        for provenance in site.target_provenance:
            facts = tuple(
                (fact.condition, fact.branch_taken)
                for fact in provenance.branch_facts
            )
            if (
                role == "python"
                and site.function == "specialize_py_call_kw"
                and facts == (("bound_method", False),)
            ):
                targets.append(provenance.target)
            elif (
                role == "bound-method"
                and site.function == "specialize_py_call_kw"
                and facts == (("bound_method", True),)
            ):
                targets.append(provenance.target)
            elif (
                role == "non-python"
                and site.function == "_Py_Specialize_CallKw"
                and facts
                == (
                    ("PyFunction_Check ( callable )", False),
                    ("PyMethod_Check ( callable )", False),
                )
            ):
                targets.append(provenance.target)
    unique = tuple(dict.fromkeys(targets))
    if len(unique) != 1:
        raise CacheConstructionError(
            f"CALL_KW {role} selector does not determine one target: {unique}"
        )
    return unique[0]


def _installation_path(
    installation_report: Any, target: str, role: str
) -> InstallationPath:
    expected = {
        "python": (
            "specialize_py_call_kw",
            (("bound_method", False),),
        ),
        "bound-method": (
            "specialize_py_call_kw",
            (("bound_method", True),),
        ),
        "non-python": (
            "_Py_Specialize_CallKw",
            (
                ("PyFunction_Check ( callable )", False),
                ("PyMethod_Check ( callable )", False),
            ),
        ),
    }[role]
    matches = [
        (site, provenance)
        for site in installation_report.sites
        for provenance in site.target_provenance
        if provenance.target == target
        and site.function == expected[0]
        and tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        == expected[1]
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one CALL_KW {role} installation, got {len(matches)}"
        )
    site, provenance = matches[0]
    if site.source_file != "Python/specialize.c":
        raise CacheConstructionError(f"CALL_KW {role} installer source changed")
    return InstallationPath(
        target=target,
        function=site.function,
        source_line=site.source_line,
        origin_line=provenance.origin_line,
        branch_facts=provenance.branch_facts,
    )


def _validate_python_installer(tokens: list[Any]) -> None:
    body = _render(_function_body(tokens, "specialize_py_call_kw"))
    _validate_python_installer_protocol(body)
    for fragment in (
        "func -> vectorcall != _PyFunction_Vectorcall",
        "kind == SPEC_FAIL_CODE_NOT_OPTIMIZED",
        "_PyFunction_GetVersionForCurrentState ( func )",
        "! _PyFunction_IsVersionValid ( version )",
        "write_u32 ( cache -> func_version , version )",
        "bound_method ?",
    ):
        _require(body, fragment, "specialize_py_call_kw")


def _validate_non_python_installer(tokens: list[Any]) -> None:
    body = _render(_function_body(tokens, "_Py_Specialize_CallKw"))
    for fragment in (
        "if ( PyFunction_Check ( callable ) )",
        "else if ( PyMethod_Check ( callable ) )",
        "specialize ( instr ,",
    ):
        _require(body, fragment, "_Py_Specialize_CallKw")


def _generic_frame_evidence(
    bytecode_tokens: list[Any],
    ceval_tokens: list[Any],
    *,
    require_specialized_guard: bool,
) -> GenericRecursionEvidence:
    generic_line, generic_tokens = _op_body(bytecode_tokens, "_DO_CALL_KW")
    generic = _render(generic_tokens)
    for fragment in (
        "_PyEvalFramePushAndInit",
        "DISPATCH_INLINED ( new_frame )",
    ):
        _require(generic, fragment, "_DO_CALL_KW")
    retained_fallback = "_Py_VectorCallInstrumentation_StackRefSteal" in generic
    consuming_fallback = all(
        fragment in generic
        for fragment in (
            "STACKREFS_TO_PYOBJECTS (",
            "CONVERSION_FAILED ( args_o )",
            "PyObject_Vectorcall",
            "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
            "DECREF_INPUTS ( )",
        )
    )
    if retained_fallback == consuming_fallback:
        raise CacheConstructionError("_DO_CALL_KW fallback protocol changed")

    frame_line, frame_tokens = _op_body(bytecode_tokens, "_PY_FRAME_KW")
    for fragment in (
        "PyTuple_GET_SIZE ( kwnames_o )",
        "_PyEvalFramePushAndInit",
        "ERROR_IF ( temp == NULL )",
    ):
        _require(_render(frame_tokens), fragment, "_PY_FRAME_KW")

    guard_line = 0
    if require_specialized_guard:
        guard_line, guard_tokens = _op_body(
            bytecode_tokens, "_CHECK_RECURSION_REMAINING"
        )
        _require(
            _render(guard_tokens),
            "tstate -> py_recursion_remaining <= 1",
            "_CHECK_RECURSION_REMAINING",
        )

    push_line, push_tokens = _op_body(bytecode_tokens, "_PUSH_FRAME")
    push = _render(push_tokens)
    _require(push, "tstate -> py_recursion_remaining --", "_PUSH_FRAME")
    if "_Py_CheckRecursiveCallPy" in push:
        raise CacheConstructionError("_PUSH_FRAME gained a recursion check")

    enter_tokens = _function_body(ceval_tokens, "_Py_EnterRecursivePy")
    enter = _render(enter_tokens)
    _require(
        enter,
        "tstate -> py_recursion_remaining -- <= 0",
        "_Py_EnterRecursivePy",
    )
    _require(
        enter,
        "_Py_CheckRecursiveCallPy ( tstate )",
        "_Py_EnterRecursivePy",
    )
    return GenericRecursionEvidence(
        bytecode_source_file="Python/bytecodes.c",
        ceval_macro_source_file="Python/ceval_macros.h",
        generic_op_line=generic_line,
        frame_op_line=frame_line,
        recursion_guard_line=guard_line,
        push_frame_line=push_line,
        enter_recursive_line=_source_line(ceval_tokens, "_Py_EnterRecursivePy"),
        generic_uses_inline_frame_entry=True,
        generic_entry_checks_recursion=True,
        specialized_push_decrements_without_check=True,
    )


def _common_lines(tokens: list[Any]) -> tuple[int, int]:
    return (
        _source_line(tokens, "specialize_py_call_kw"),
        _source_line(tokens, "_Py_Specialize_CallKw"),
    )


def build_python_frame_call_kw_construction_report(
    cpython_root: Path,
) -> PythonFrameCallKwConstructionReport:
    session = _session(
        cpython_root,
        (
            "Python/specialize.c",
            "Python/bytecodes.c",
            "Python/ceval_macros.h",
            "Include/internal/pycore_code.h",
            "Objects/funcobject.c",
        ),
    )
    specialize = _tokens(session, "Python/specialize.c")
    _validate_python_installer(specialize)
    installation_report = build_installation_report(session.cpython_root)
    target = _target_for_role(installation_report, "python")
    execution = validate_call_kw_rule(extract_from_session(session, target))
    if execution.variant_id not in {
        "keyword-python",
        "keyword-python-implicit-stack",
    }:
        raise CacheConstructionError(
            "CALL_KW Python frame structural classification changed"
        )
    if not execution.has_recursion_guard:
        raise CacheConstructionError("CALL_KW Python frame lost recursion guard")
    layout, cache_size = _cache(session)
    python_line, dispatcher_line = _common_lines(specialize)
    return PythonFrameCallKwConstructionReport(
        CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        "Python/specialize.c",
        "specialize_py_call_kw",
        python_line,
        "_Py_Specialize_CallKw",
        dispatcher_line,
        "Include/internal/pycore_code.h",
        layout,
        cache_size,
        _installation_path(installation_report, target, "python"),
        _generic_frame_evidence(
            _tokens(session, "Python/bytecodes.c"),
            _tokens(session, "Python/ceval_macros.h"),
            require_specialized_guard=True,
        ),
        execution,
        _invalidation_evidence(session.cpython_root),
        VerificationResult(
            target,
            "proved",
            "CPythonCallKw.call_kw_py_refinement",
            None,
            None,
            None,
        ),
        (FRAME_CONTRACT, KWNAMES_CONTRACT, PROFILE_CONTRACT),
    )


def build_bound_method_call_kw_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    specialize_source: Path | None = None,
    ceval_source: Path | None = None,
    function_source: Path | None = None,
    layout_source: Path | None = None,
) -> BoundMethodCallKwConstructionReport:
    session = _session(
        cpython_root,
        (
            "Python/specialize.c",
            "Python/bytecodes.c",
            "Python/ceval_macros.h",
            "Include/internal/pycore_code.h",
            "Objects/funcobject.c",
        ),
        bytecodes_source=bytecodes_source,
    )
    specialize = _tokens(
        session, "Python/specialize.c", specialize_source
    )
    _validate_python_installer(specialize)
    installation_report = build_installation_report(
        session.cpython_root,
        bytecodes_source=bytecodes_source,
        specialize_source=specialize_source,
    )
    target = _target_for_role(installation_report, "bound-method")
    execution = validate_call_kw_rule(extract_from_session(session, target))
    if execution.variant_id not in {
        "keyword-bound-method",
        "keyword-bound-python",
        "keyword-bound-method-implicit-stack",
        "keyword-bound-python-implicit-stack",
    }:
        raise CacheConstructionError(
            "CALL_KW bound-method structural classification changed"
        )
    layout, cache_size = _cache(session, layout_source)
    python_line, dispatcher_line = _common_lines(specialize)
    guarded = execution.has_recursion_guard
    return BoundMethodCallKwConstructionReport(
        CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        "Python/specialize.c",
        "specialize_py_call_kw",
        python_line,
        "_Py_Specialize_CallKw",
        dispatcher_line,
        "Include/internal/pycore_code.h",
        layout,
        cache_size,
        _installation_path(installation_report, target, "bound-method"),
        _generic_frame_evidence(
            _tokens(session, "Python/bytecodes.c", bytecodes_source),
            _tokens(session, "Python/ceval_macros.h", ceval_source),
            require_specialized_guard=guarded,
        ),
        execution,
        _invalidation_evidence(
            session.cpython_root,
            bytecodes_source=bytecodes_source,
            function_source=function_source,
        ),
        VerificationResult(
            target,
            "proved" if guarded else "refuted",
            (
                "CPythonCallKw.call_kw_bound_method_guarded_refinement"
                if guarded
                else "CPythonCallKw.call_kw_bound_method_refinement_in_safe_region"
            ),
            (
                None
                if guarded
                else (
                    "the extracted guard admits recursion_remaining = 0, while "
                    "generic inline entry raises RecursionError and specialized "
                    "_PUSH_FRAME does not check before entering"
                )
            ),
            None if guarded else "_CHECK_RECURSION_REMAINING",
            (
                None
                if guarded
                else (
                    "CPythonCallKw."
                    "call_kw_bound_method_extracted_guard_not_sufficient_for_refinement"
                )
            ),
        ),
        (FRAME_CONTRACT, KWNAMES_CONTRACT, PROFILE_CONTRACT),
    )


def build_non_python_call_kw_construction_report(
    cpython_root: Path,
) -> NonPythonCallKwConstructionReport:
    session = _session(
        cpython_root,
        ("Python/specialize.c", "Python/bytecodes.c"),
    )
    specialize = _tokens(session, "Python/specialize.c")
    _validate_non_python_installer(specialize)
    installation_report = build_installation_report(session.cpython_root)
    target = _target_for_role(installation_report, "non-python")
    execution = validate_call_kw_rule(extract_from_session(session, target))
    if execution.variant_id == "keyword-non-python":
        direct_contract = NON_PYTHON_CONTRACT
    elif execution.variant_id == "keyword-non-python-consuming":
        direct_contract = NON_PYTHON_CONSUMING_CONTRACT
    else:
        raise CacheConstructionError(
            "CALL_KW non-Python execution protocol is unsupported"
        )
    python_line, dispatcher_line = _common_lines(specialize)
    return NonPythonCallKwConstructionReport(
        CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        "Python/specialize.c",
        "specialize_py_call_kw",
        python_line,
        "_Py_Specialize_CallKw",
        dispatcher_line,
        _installation_path(installation_report, target, "non-python"),
        execution,
        VerificationResult(
            target,
            "proved",
            "CPythonCallKw.call_kw_non_py_refinement",
            None,
            None,
            None,
        ),
        (direct_contract, KWNAMES_CONTRACT, PROFILE_CONTRACT),
    )


def combine_call_kw_capability_reports(
    python: PythonFrameCallKwConstructionReport,
    bound: BoundMethodCallKwConstructionReport,
    non_python: NonPythonCallKwConstructionReport,
) -> CallKwConstructionReport:
    reports = (python, bound, non_python)
    identities = {(report.cpython_version, report.commit) for report in reports}
    if len(identities) != 1 or any(
        report.schema_version != CALL_KW_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION
        for report in reports
    ):
        raise ValueError("CALL_KW capability reports do not share one source")
    if (
        python.cache_layout != bound.cache_layout
        or python.cache_size != bound.cache_size
        or python.invalidation != bound.invalidation
        or python.python_installer_line != bound.python_installer_line
        or len(
            {
                python.installation.target,
                bound.installation.target,
                non_python.installation.target,
            }
        )
        != 3
    ):
        raise ValueError("CALL_KW capability reports disagree on shared facts")
    targets = CallKwTargets(
        python.installation.target,
        bound.installation.target,
        non_python.installation.target,
    )
    return CallKwConstructionReport(
        schema_version=2,
        cpython_version=python.cpython_version,
        commit=python.commit,
        targets=targets,
        cache_layout_source=python.cache_layout_source,
        cache_layout=python.cache_layout,
        cache_size=python.cache_size,
        installer=InstallerEvidence(
            source_file=python.installer_source_file,
            python_installer=python.python_installer,
            python_installer_line=python.python_installer_line,
            dispatcher=non_python.dispatcher,
            dispatcher_line=non_python.dispatcher_line,
            requires_specialization_enabled=True,
            requires_default_vectorcall=True,
            requires_optimized_code=True,
            validates_function_version=True,
            writes_function_version_cache=True,
            distinguishes_bound_method=True,
            non_python_fallback=True,
            paths=(
                python.installation,
                bound.installation,
                non_python.installation,
            ),
        ),
        generic_recursion=python.generic_recursion,
        execution=(python.execution, bound.execution, non_python.execution),
        invalidation=python.invalidation,
        verification_results=(
            python.verification_result,
            bound.verification_result,
            non_python.verification_result,
        ),
        remaining_trusted_contracts=(
            FRAME_CONTRACT,
            NON_PYTHON_CONTRACT,
            KWNAMES_CONTRACT,
            PROFILE_CONTRACT,
        ),
    )
