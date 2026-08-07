from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    _cache_layout,
    _significant,
)
from .call_construction import (
    CALL_CONSTRUCTION_SCHEMA_VERSION,
    BoundMethodDispatcherEvidence,
    BuiltinExecutionEvidence,
    BuiltinInstallationEvidence,
    CallConstructionReport,
    DispatcherEvidence,
    ExecutionEvidence,
    FixedPurposeExecutionEvidence,
    FixedPurposeInstallationEvidence,
    InstallationEvidence,
    InvalidationEvidence,
    MethodDescriptorExecutionEvidence,
    MethodDescriptorInstallationEvidence,
    NonPyExecutionEvidence,
    NonPyInstallationEvidence,
    OneArgExecutionEvidence,
    OneArgInstallationEvidence,
    _bound_method_dispatcher_evidence,
    _builtin_execution_evidence,
    _builtin_installation_evidence,
    _discover_python_call_targets,
    _dispatcher_evidence,
    _execution_evidence,
    _fixed_purpose_execution_evidence,
    _fixed_purpose_installation_evidence,
    _installation_evidence,
    _invalidation_evidence,
    _method_descriptor_execution_evidence,
    _method_descriptor_installation_evidence,
    _non_py_execution_evidence,
    _non_py_installation_evidence,
    _one_arg_execution_evidence,
    _one_arg_installation_evidence,
)
from .extractor import (
    ExtractionError,
    ExtractionSession,
    analyze_cpython,
    analyze_cpython_source_file,
)
from .installations import build_installation_report


CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION = 1

FUNCTION_VERSION_CONTRACT = (
    "matching function versions preserve the default Python vectorcall path "
    "and all call-critical function attributes"
)
EXACT_FRAME_CONTRACT = (
    "_PyFrame_PushUnchecked argument transfer, return-offset save, and "
    "_PUSH_FRAME observe the same eventual Python result as generic vectorcall"
)
GENERAL_FRAME_CONTRACT = (
    "_PyEvalFramePushAndInit argument/default binding, including its Python "
    "exception outcome, plus frame transfer observes the same result as "
    "generic vectorcall"
)
GENERIC_VECTORCALL_CONTRACT = (
    "with monitoring inactive, _Py_VectorCall_StackRefSteal and the generic "
    "CALL instrumentation wrapper have the same return or Python-exception "
    "outcome"
)
GENERIC_VECTORCALL_CONSUMING_CONTRACT = (
    "with monitoring inactive, converting positional stackrefs to borrowed "
    "PyObject arguments, calling PyObject_Vectorcall, cleaning the temporary "
    "argument array, and decrefing the consumed inputs has the same return or "
    "Python-exception outcome as generic CALL"
)
PERIODIC_CONTRACT = (
    "the shared _CHECK_PERIODIC_AT_END contract preserves its post-call "
    "Python exception outcome"
)
PERIODIC_CONSUMING_CONTRACT = (
    "the shared consuming _CHECK_PERIODIC contract preserves its post-call "
    "Python exception outcome"
)
BUILTIN_FAST_CONTRACT = (
    "for an exact PyCFunction with matching METH_FASTCALL flags, "
    "_Py_BuiltinCallFast*_StackRef has the same return or Python-exception "
    "outcome as generic vectorcall"
)
BUILTIN_FAST_CONSUMING_CONTRACT = (
    "for an exact PyCFunction with matching METH_FASTCALL flags, converting "
    "the consumed stackrefs to borrowed PyObject arguments, calling the "
    "matching PyCFunction pointer, cleaning the temporary argument array, "
    "and decrefing the consumed inputs has the same return or "
    "Python-exception outcome as generic vectorcall"
)
METHOD_DESCRIPTOR_CONTRACT = (
    "for an exact PyMethodDescr_Type callable, matching receiver type, arity, "
    "flags, and recursion guard make the direct method-descriptor helper "
    "equivalent to generic vectorcall"
)
METHOD_DESCRIPTOR_CONSUMING_CONTRACT = (
    "for an exact PyMethodDescr_Type callable with matching receiver type, "
    "arity, flags, and recursion guard, the consuming direct C-function "
    "call, stackref conversion or trampoline, cleanup, and decref protocol "
    "has the same return or Python-exception outcome as generic vectorcall"
)
ONE_ARG_CLASS_CONTRACT = (
    "for exact type/str/tuple builtin classes installed with one argument, "
    "the direct Py_TYPE/PyObject_Str/PySequence_Tuple path has the generic "
    "vectorcall outcome; CALL_TYPE_1 also relies on the excluded "
    "pending-periodic-exception profile"
)
BUILTIN_O_CONTRACT = (
    "for CALL_BUILTIN_O, specialize_c_call's non-null function check plus the "
    "direct METH_O trampoline has the generic vectorcall outcome"
)
LEN_CONTRACT = (
    "for the source-identified builtin len callable installed at oparg one, "
    "PyObject_Length followed by exact-int boxing has the generic vectorcall "
    "outcome under the excluded allocation and pending-periodic-exception "
    "profile"
)

ALL_CALL_CONTRACTS = (
    FUNCTION_VERSION_CONTRACT,
    EXACT_FRAME_CONTRACT,
    GENERAL_FRAME_CONTRACT,
    GENERIC_VECTORCALL_CONTRACT,
    PERIODIC_CONTRACT,
    BUILTIN_FAST_CONTRACT,
    METHOD_DESCRIPTOR_CONTRACT,
    ONE_ARG_CLASS_CONTRACT,
    BUILTIN_O_CONTRACT,
    LEN_CONTRACT,
)


class _SerializableReport:
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PythonFrameCallConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    dispatcher: DispatcherEvidence
    bound_method_dispatcher: BoundMethodDispatcherEvidence
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation: InstallationEvidence
    execution: ExecutionEvidence
    bound_method_execution: ExecutionEvidence
    general_execution: ExecutionEvidence
    bound_method_general_execution: ExecutionEvidence
    invalidation: InvalidationEvidence
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class NonPythonGeneralCallConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    non_py_installation: NonPyInstallationEvidence
    non_py_execution: NonPyExecutionEvidence
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class BuiltinFastCallConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    builtin_installation: BuiltinInstallationEvidence
    builtin_execution: BuiltinExecutionEvidence
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class MethodDescriptorCallConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    method_descriptor_installation: MethodDescriptorInstallationEvidence
    method_descriptor_execution: MethodDescriptorExecutionEvidence
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class OneArgBuiltinClassCallConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    one_arg_installation: OneArgInstallationEvidence
    one_arg_execution: OneArgExecutionEvidence
    remaining_trusted_contracts: tuple[str, ...]


@dataclass(frozen=True)
class FixedPurposeOneArgCallConstructionReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    fixed_purpose_installation: FixedPurposeInstallationEvidence
    fixed_purpose_execution: FixedPurposeExecutionEvidence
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
            raise ExtractionError(f"missing CALL capability source: {relative}")
    return session


def _specialize_tokens(
    session: ExtractionSession, source: Path | None = None
) -> list[Any]:
    path = (
        session.cpython_root / "Python" / "specialize.c"
        if source is None
        else source.resolve()
    )
    if not path.is_file():
        raise ExtractionError(f"missing CALL specialization source: {path}")
    lexer = session.analyzer.lexer
    return _significant(
        lexer.tokenize(path.read_text(), filename=str(path)), lexer
    )


def _call_cache_layout(
    session: ExtractionSession, source: Path | None = None
) -> tuple[tuple[CacheField, ...], int]:
    path = (
        session.cpython_root / "Include" / "internal" / "pycore_code.h"
        if source is None
        else source.resolve()
    )
    if not path.is_file():
        raise ExtractionError(f"missing CALL cache-layout source: {path}")
    lexer = session.analyzer.lexer
    tokens = _significant(
        lexer.tokenize(path.read_text(), filename=str(path)), lexer
    )
    layout, size = _cache_layout(tokens, "_PyCallCache")
    if tuple(
        (field.name, field.c_type, field.offset, field.size) for field in layout
    ) != (
        ("counter", "_Py_BackoffCounter", 0, 1),
        ("func_version", "uint16_t", 1, 2),
    ) or size != 3:
        raise CacheConstructionError("_PyCallCache layout changed")
    return layout, size


def build_python_frame_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    specialize_source: Path | None = None,
    function_source: Path | None = None,
    layout_source: Path | None = None,
) -> PythonFrameCallConstructionReport:
    session = _session(
        cpython_root,
        (
            "Python/specialize.c",
            "Python/bytecodes.c",
            "Objects/funcobject.c",
            "Include/internal/pycore_code.h",
        ),
        bytecodes_source=bytecodes_source,
    )
    tokens = _specialize_tokens(session, specialize_source)
    layout, cache_size = _call_cache_layout(session, layout_source)
    installations = build_installation_report(
        session.cpython_root,
        bytecodes_source=bytecodes_source,
        specialize_source=specialize_source,
    )
    targets = _discover_python_call_targets(installations)
    return PythonFrameCallConstructionReport(
        schema_version=CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        dispatcher=_dispatcher_evidence(tokens),
        bound_method_dispatcher=_bound_method_dispatcher_evidence(tokens),
        cache_layout_source="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        installation=_installation_evidence(
            session.cpython_root, tokens, installations, targets
        ),
        execution=_execution_evidence(session, targets.direct_exact, "direct-exact"),
        bound_method_execution=_execution_evidence(
            session, targets.bound_exact, "bound-exact"
        ),
        general_execution=_execution_evidence(
            session, targets.direct_general, "direct-general"
        ),
        bound_method_general_execution=_execution_evidence(
            session, targets.bound_general, "bound-general"
        ),
        invalidation=_invalidation_evidence(
            session.cpython_root,
            bytecodes_source=bytecodes_source,
            function_source=function_source,
        ),
        remaining_trusted_contracts=(
            FUNCTION_VERSION_CONTRACT,
            EXACT_FRAME_CONTRACT,
            GENERAL_FRAME_CONTRACT,
            GENERIC_VECTORCALL_CONTRACT,
        ),
    )


def build_non_python_general_call_construction_report(
    cpython_root: Path,
) -> NonPythonGeneralCallConstructionReport:
    session = _session(cpython_root, ("Python/specialize.c", "Python/bytecodes.c"))
    execution = _non_py_execution_evidence(session)
    retained = execution.macro_parts[-1:] == ("_CHECK_PERIODIC_AT_END",)
    consuming = execution.macro_parts[-1:] == ("_CHECK_PERIODIC",)
    if retained:
        direct_contract = GENERIC_VECTORCALL_CONTRACT
        periodic_contract = PERIODIC_CONTRACT
    elif consuming:
        direct_contract = GENERIC_VECTORCALL_CONSUMING_CONTRACT
        periodic_contract = PERIODIC_CONSUMING_CONTRACT
    else:
        raise CacheConstructionError(
            "non-Python CALL execution protocol is unsupported"
        )
    return NonPythonGeneralCallConstructionReport(
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        _non_py_installation_evidence(session.cpython_root),
        execution,
        (direct_contract, periodic_contract),
    )


def build_builtin_fast_call_construction_report(
    cpython_root: Path,
) -> BuiltinFastCallConstructionReport:
    session = _session(cpython_root, ("Python/specialize.c", "Python/bytecodes.c"))
    execution = _builtin_execution_evidence(session)
    output_protocols = {
        execution.fast.fast_outputs,
        execution.fast_with_keywords.fast_outputs,
    }
    if output_protocols == {("callable", "self_or_null", "args")}:
        periodic_contract = PERIODIC_CONTRACT
        direct_contract = BUILTIN_FAST_CONTRACT
    elif output_protocols == {("res",)}:
        periodic_contract = PERIODIC_CONSUMING_CONTRACT
        direct_contract = BUILTIN_FAST_CONSUMING_CONTRACT
    else:
        raise CacheConstructionError(
            "builtin FASTCALL variants use inconsistent execution protocols"
        )
    return BuiltinFastCallConstructionReport(
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        _builtin_installation_evidence(session.cpython_root),
        execution,
        (periodic_contract, direct_contract),
    )


def build_method_descriptor_call_construction_report(
    cpython_root: Path,
) -> MethodDescriptorCallConstructionReport:
    session = _session(cpython_root, ("Python/specialize.c", "Python/bytecodes.c"))
    execution = _method_descriptor_execution_evidence(session)
    output_protocols = {
        execution.fast.fast_outputs,
        execution.fast_with_keywords.fast_outputs,
        execution.noargs.fast_outputs,
        execution.one_arg.fast_outputs,
    }
    if output_protocols == {
        ("callable", "self_or_null", "args"),
        ("res", "c", "s"),
        ("res", "c", "s", "a"),
    }:
        periodic_contract = PERIODIC_CONTRACT
        direct_contract = METHOD_DESCRIPTOR_CONTRACT
    elif output_protocols == {("res",)}:
        periodic_contract = PERIODIC_CONSUMING_CONTRACT
        direct_contract = METHOD_DESCRIPTOR_CONSUMING_CONTRACT
    else:
        raise CacheConstructionError(
            "method-descriptor variants use inconsistent execution protocols"
        )
    return MethodDescriptorCallConstructionReport(
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        _method_descriptor_installation_evidence(session.cpython_root),
        execution,
        (periodic_contract, direct_contract),
    )


def build_one_arg_builtin_class_call_construction_report(
    cpython_root: Path,
) -> OneArgBuiltinClassCallConstructionReport:
    session = _session(cpython_root, ("Python/specialize.c", "Python/bytecodes.c"))
    return OneArgBuiltinClassCallConstructionReport(
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        _one_arg_installation_evidence(session.cpython_root),
        _one_arg_execution_evidence(session),
        (ONE_ARG_CLASS_CONTRACT,),
    )


def build_fixed_purpose_one_arg_call_construction_report(
    cpython_root: Path,
) -> FixedPurposeOneArgCallConstructionReport:
    session = _session(cpython_root, ("Python/specialize.c", "Python/bytecodes.c"))
    tokens = _specialize_tokens(session)
    return FixedPurposeOneArgCallConstructionReport(
        CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION,
        session.cpython_version,
        session.commit,
        _fixed_purpose_installation_evidence(session.cpython_root, tokens),
        _fixed_purpose_execution_evidence(session),
        (BUILTIN_O_CONTRACT, LEN_CONTRACT),
    )


def combine_call_capability_reports(
    frame: PythonFrameCallConstructionReport,
    non_python: NonPythonGeneralCallConstructionReport,
    builtin: BuiltinFastCallConstructionReport,
    method_descriptor: MethodDescriptorCallConstructionReport,
    one_arg: OneArgBuiltinClassCallConstructionReport,
    fixed: FixedPurposeOneArgCallConstructionReport,
) -> CallConstructionReport:
    reports = (frame, non_python, builtin, method_descriptor, one_arg, fixed)
    identities = {(report.cpython_version, report.commit) for report in reports}
    if len(identities) != 1 or any(
        report.schema_version != CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION
        for report in reports
    ):
        raise ValueError("CALL capability reports do not share one source identity")
    return CallConstructionReport(
        schema_version=CALL_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=frame.cpython_version,
        commit=frame.commit,
        dispatcher=frame.dispatcher,
        bound_method_dispatcher=frame.bound_method_dispatcher,
        cache_layout_source=frame.cache_layout_source,
        cache_layout=frame.cache_layout,
        cache_size=frame.cache_size,
        installation=frame.installation,
        execution=frame.execution,
        bound_method_execution=frame.bound_method_execution,
        general_execution=frame.general_execution,
        bound_method_general_execution=frame.bound_method_general_execution,
        non_py_installation=non_python.non_py_installation,
        non_py_execution=non_python.non_py_execution,
        builtin_installation=builtin.builtin_installation,
        builtin_execution=builtin.builtin_execution,
        method_descriptor_installation=(
            method_descriptor.method_descriptor_installation
        ),
        method_descriptor_execution=method_descriptor.method_descriptor_execution,
        one_arg_installation=one_arg.one_arg_installation,
        one_arg_execution=one_arg.one_arg_execution,
        fixed_purpose_installation=fixed.fixed_purpose_installation,
        fixed_purpose_execution=fixed.fixed_purpose_execution,
        invalidation=frame.invalidation,
        remaining_trusted_contracts=ALL_CALL_CONTRACTS,
    )
