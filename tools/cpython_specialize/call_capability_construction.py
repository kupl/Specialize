from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

from .source_effect_ir import SourceEvidenceBinding
from .call_frame_component_construction import (
    CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
    PythonFrameCallConstructionReport,
    build_python_frame_call_construction_report as _build_python_frame_component,
)
from .call_non_python_component_construction import (
    CALL_NON_PYTHON_CONSTRUCTION_SCHEMA_VERSION,
    NonPythonGeneralCallConstructionReport,
    build_non_python_general_call_construction_report as _build_non_python_component,
)
from .call_builtin_component_construction import (
    CALL_BUILTIN_CONSTRUCTION_SCHEMA_VERSION,
    BuiltinFastCallConstructionReport,
    build_builtin_fast_call_construction_report as _build_builtin_component,
)
from .call_method_descriptor_component_construction import (
    CALL_METHOD_DESCRIPTOR_CONSTRUCTION_SCHEMA_VERSION,
    MethodDescriptorCallConstructionReport,
    build_method_descriptor_call_construction_report as _build_method_descriptor_component,
)
from .call_one_arg_component_construction import (
    CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION,
    OneArgBuiltinClassCallConstructionReport,
    build_one_arg_builtin_class_call_construction_report as _build_one_arg_component,
)
from .call_fixed_component_construction import (
    CALL_FIXED_CONSTRUCTION_SCHEMA_VERSION,
    FixedPurposeOneArgCallConstructionReport,
    build_fixed_purpose_one_arg_call_construction_report as _build_fixed_component,
)


CALL_CAPABILITY_CONSTRUCTION_SCHEMA_VERSION = 2
CALL_COMBINED_CONSTRUCTION_SCHEMA_VERSION = 11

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
class CombinedCallCapabilityReport(_SerializableReport):
    schema_version: int
    cpython_version: str
    commit: str
    python_frame: PythonFrameCallConstructionReport
    non_python: NonPythonGeneralCallConstructionReport
    builtin: BuiltinFastCallConstructionReport
    method_descriptor: MethodDescriptorCallConstructionReport
    one_arg: OneArgBuiltinClassCallConstructionReport
    fixed: FixedPurposeOneArgCallConstructionReport
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()


def build_python_frame_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    specialize_source: Path | None = None,
    function_source: Path | None = None,
    layout_source: Path | None = None,
) -> PythonFrameCallConstructionReport:
    return _build_python_frame_component(
        cpython_root,
        bytecodes_source=bytecodes_source,
        specialize_source=specialize_source,
        function_source=function_source,
        layout_source=layout_source,
    )


def build_non_python_general_call_construction_report(
    cpython_root: Path,
) -> NonPythonGeneralCallConstructionReport:
    return _build_non_python_component(cpython_root)


def build_builtin_fast_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> BuiltinFastCallConstructionReport:
    return _build_builtin_component(
        cpython_root, bytecodes_source=bytecodes_source
    )


def build_method_descriptor_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    source_overrides: Mapping[str, Path] | None = None,
) -> MethodDescriptorCallConstructionReport:
    return _build_method_descriptor_component(
        cpython_root,
        bytecodes_source=bytecodes_source,
        source_overrides=source_overrides,
    )


def build_one_arg_builtin_class_call_construction_report(
    cpython_root: Path,
) -> OneArgBuiltinClassCallConstructionReport:
    return _build_one_arg_component(cpython_root)


def build_fixed_purpose_one_arg_call_construction_report(
    cpython_root: Path,
) -> FixedPurposeOneArgCallConstructionReport:
    return _build_fixed_component(cpython_root)


def combine_call_capability_reports(
    frame: PythonFrameCallConstructionReport,
    non_python: NonPythonGeneralCallConstructionReport,
    builtin: BuiltinFastCallConstructionReport,
    method_descriptor: MethodDescriptorCallConstructionReport,
    one_arg: OneArgBuiltinClassCallConstructionReport,
    fixed: FixedPurposeOneArgCallConstructionReport,
) -> CombinedCallCapabilityReport:
    reports = (frame, non_python, builtin, method_descriptor, one_arg, fixed)
    identities = {(report.cpython_version, report.commit) for report in reports}
    if (
        len(identities) != 1
        or frame.schema_version != CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION
        or non_python.schema_version
        != CALL_NON_PYTHON_CONSTRUCTION_SCHEMA_VERSION
        or builtin.schema_version != CALL_BUILTIN_CONSTRUCTION_SCHEMA_VERSION
        or method_descriptor.schema_version
        != CALL_METHOD_DESCRIPTOR_CONSTRUCTION_SCHEMA_VERSION
        or one_arg.schema_version != CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION
        or fixed.schema_version != CALL_FIXED_CONSTRUCTION_SCHEMA_VERSION
    ):
        raise ValueError("CALL capability reports do not share one source identity")
    return CombinedCallCapabilityReport(
        schema_version=CALL_COMBINED_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=frame.cpython_version,
        commit=frame.commit,
        python_frame=frame,
        non_python=non_python,
        builtin=builtin,
        method_descriptor=method_descriptor,
        one_arg=one_arg,
        fixed=fixed,
        source_effect_bindings=tuple(sorted(
            (
                binding
                for report in reports
                for binding in report.source_effect_bindings
            ),
            key=lambda binding: (
                binding.capability,
                binding.source_effect_semantic_hash,
                binding.interprocedural_binding_hash,
            ),
        )),
    )
