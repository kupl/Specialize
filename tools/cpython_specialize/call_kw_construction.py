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
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact, build_installation_report
from .ir import RuntimeEffect, UopPart
from .version_invalidation import build_version_invalidation_report


CALL_KW_CONSTRUCTION_SCHEMA_VERSION = 2
PY_TARGET = "CALL_KW_PY"
BOUND_METHOD_TARGET = "CALL_KW_BOUND_METHOD"
NON_PY_TARGET = "CALL_KW_NON_PY"
TARGETS = (PY_TARGET, BOUND_METHOD_TARGET, NON_PY_TARGET)


@dataclass(frozen=True)
class CallKwTargets:
    python: str
    bound_method: str
    non_python: str


@dataclass(frozen=True)
class InstallationPath:
    target: str
    function: str
    source_line: int
    origin_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class InstallerEvidence:
    source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    requires_specialization_enabled: bool
    requires_default_vectorcall: bool
    requires_optimized_code: bool
    validates_function_version: bool
    writes_function_version_cache: bool
    distinguishes_bound_method: bool
    non_python_fallback: bool
    paths: tuple[InstallationPath, ...]


@dataclass(frozen=True)
class ExecutionEvidence:
    variant_id: str
    target: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    fast_action_kind: str
    fast_action_uop: str
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str
    has_recursion_guard: bool


@dataclass(frozen=True)
class GenericRecursionEvidence:
    bytecode_source_file: str
    ceval_macro_source_file: str
    generic_op_line: int
    frame_op_line: int
    recursion_guard_line: int
    push_frame_line: int
    enter_recursive_line: int
    generic_uses_inline_frame_entry: bool
    generic_entry_checks_recursion: bool
    specialized_push_decrements_without_check: bool


@dataclass(frozen=True)
class InvalidationEvidence:
    source_file: str
    clear_function: str
    clear_line: int
    mutators: tuple[str, ...]


@dataclass(frozen=True)
class VerificationResult:
    target: str
    status: str
    theorem: str
    reason: str | None
    missing_source_guard: str | None
    counterexample_theorem: str | None


@dataclass(frozen=True)
class CallKwConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    targets: CallKwTargets
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installer: InstallerEvidence
    generic_recursion: GenericRecursionEvidence
    execution: tuple[ExecutionEvidence, ...]
    invalidation: InvalidationEvidence
    verification_results: tuple[VerificationResult, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _source_line(tokens: list[Any], name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text == name and tokens[index + 1].text == "(":
            return token.line
    raise CacheConstructionError(f"function definition not found: {name}")


def _require(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


_RETAINED_PEP523_INSTALLER_CHECK = (
    "! _PyInterpreterState_IsSpecializationEnabled "
    "( _PyInterpreterState_GET ( ) )"
)
_DIRECT_PEP523_INSTALLER_CHECK = (
    "_PyInterpreterState_GET ( ) -> eval_frame"
)


def _validate_python_installer_protocol(body: str) -> str:
    matches = tuple(
        protocol
        for protocol in (
            _RETAINED_PEP523_INSTALLER_CHECK,
            _DIRECT_PEP523_INSTALLER_CHECK,
        )
        if body.count(f"if ( {protocol} ) {{") == 1
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            "specialize_py_call_kw PEP 523 protocol changed"
        )
    return matches[0]


def _discover_call_kw_targets(report: Any) -> CallKwTargets:
    roles: dict[str, list[str]] = {
        "python": [],
        "bound_method": [],
        "non_python": [],
    }
    for site in report.sites:
        for provenance in site.target_provenance:
            facts = tuple(
                (fact.condition, fact.branch_taken)
                for fact in provenance.branch_facts
            )
            if site.function == "specialize_py_call_kw" and facts == (
                ("bound_method", False),
            ):
                roles["python"].append(provenance.target)
            elif site.function == "specialize_py_call_kw" and facts == (
                ("bound_method", True),
            ):
                roles["bound_method"].append(provenance.target)
            elif site.function == "_Py_Specialize_CallKw" and facts == (
                ("PyFunction_Check ( callable )", False),
                ("PyMethod_Check ( callable )", False),
            ):
                roles["non_python"].append(provenance.target)
    unique = {
        role: tuple(dict.fromkeys(targets)) for role, targets in roles.items()
    }
    if any(len(targets) != 1 for targets in unique.values()):
        raise CacheConstructionError(
            f"CALL_KW selector paths do not determine unique targets: {unique}"
        )
    targets = CallKwTargets(
        python=unique["python"][0],
        bound_method=unique["bound_method"][0],
        non_python=unique["non_python"][0],
    )
    if len({targets.python, targets.bound_method, targets.non_python}) != 3:
        raise CacheConstructionError("CALL_KW selector roles alias one target")
    return targets


def _installation_evidence(
    tokens: list[Any], report: Any, targets: CallKwTargets
) -> InstallerEvidence:
    py_body = _render(_function_body(tokens, "specialize_py_call_kw"))
    _validate_python_installer_protocol(py_body)
    for fragment in (
        "func -> vectorcall != _PyFunction_Vectorcall",
        "kind == SPEC_FAIL_CODE_NOT_OPTIMIZED",
        "_PyFunction_GetVersionForCurrentState ( func )",
        "! _PyFunction_IsVersionValid ( version )",
        "write_u32 ( cache -> func_version , version )",
        "bound_method ?",
    ):
        _require(py_body, fragment, "specialize_py_call_kw")

    dispatcher_body = _render(_function_body(tokens, "_Py_Specialize_CallKw"))
    for fragment in (
        "if ( PyFunction_Check ( callable ) )",
        "specialize_py_call_kw ( ( PyFunctionObject * ) callable , instr , nargs , false )",
        "else if ( PyMethod_Check ( callable ) )",
        "( ( PyMethodObject * ) callable ) -> im_func",
        "specialize_py_call_kw ( ( PyFunctionObject * ) func , instr , nargs , true )",
        "specialize ( instr ,",
    ):
        _require(dispatcher_body, fragment, "_Py_Specialize_CallKw")

    paths: list[InstallationPath] = []
    expected = {
        targets.python: (
            "specialize_py_call_kw",
            (("bound_method", False),),
        ),
        targets.bound_method: (
            "specialize_py_call_kw",
            (("bound_method", True),),
        ),
        targets.non_python: (
            "_Py_Specialize_CallKw",
            (
                ("PyFunction_Check ( callable )", False),
                ("PyMethod_Check ( callable )", False),
            ),
        ),
    }
    for target in (targets.python, targets.bound_method, targets.non_python):
        matches = [
            (site, provenance)
            for site in report.sites
            for provenance in site.target_provenance
            if provenance.target == target
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation provenance, got {len(matches)}"
            )
        site, provenance = matches[0]
        function, facts = expected[target]
        actual_facts = tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        if (
            site.source_file != "Python/specialize.c"
            or site.function != function
            or actual_facts != facts
        ):
            raise CacheConstructionError(f"{target} installation path changed")
        paths.append(
            InstallationPath(
                target=target,
                function=site.function,
                source_line=site.source_line,
                origin_line=provenance.origin_line,
                branch_facts=provenance.branch_facts,
            )
        )

    return InstallerEvidence(
        source_file="Python/specialize.c",
        python_installer="specialize_py_call_kw",
        python_installer_line=_source_line(tokens, "specialize_py_call_kw"),
        dispatcher="_Py_Specialize_CallKw",
        dispatcher_line=_source_line(tokens, "_Py_Specialize_CallKw"),
        requires_specialization_enabled=True,
        requires_default_vectorcall=True,
        requires_optimized_code=True,
        validates_function_version=True,
        writes_function_version_cache=True,
        distinguishes_bound_method=True,
        non_python_fallback=True,
        paths=tuple(paths),
    )


_PARTS_BY_VARIANT = {
    "keyword-python": (
        "_RECORD_CALLABLE_KW",
        "unused/1",
        "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION_KW",
        "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_KW",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "keyword-bound-method": (
        "_RECORD_CALLABLE_KW",
        "unused/1",
        "_CHECK_PEP_523",
        "_CHECK_METHOD_VERSION_KW",
        "_EXPAND_METHOD_KW",
        "flush",
        "_PY_FRAME_KW",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "keyword-bound-python": (
        "_RECORD_CALLABLE_KW",
        "unused/1",
        "_CHECK_PEP_523",
        "_CHECK_METHOD_VERSION_KW",
        "_EXPAND_METHOD_KW",
        "flush",
        "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_KW",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "keyword-python-implicit-stack": (
        "unused/1",
        "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION_KW",
        "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_KW",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "keyword-bound-method-implicit-stack": (
        "unused/1",
        "_CHECK_PEP_523",
        "_CHECK_METHOD_VERSION_KW",
        "_EXPAND_METHOD_KW",
        "flush",
        "_PY_FRAME_KW",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "keyword-bound-python-implicit-stack": (
        "unused/1",
        "_CHECK_PEP_523",
        "_CHECK_METHOD_VERSION_KW",
        "_EXPAND_METHOD_KW",
        "flush",
        "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_KW",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "keyword-non-python": (
        "unused/1",
        "unused/2",
        "_CHECK_IS_NOT_PY_CALLABLE_KW",
        "_CALL_KW_NON_PY",
        "_CHECK_PERIODIC_AT_END",
    ),
    "keyword-non-python-consuming": (
        "unused/1",
        "unused/2",
        "_CHECK_IS_NOT_PY_CALLABLE_KW",
        "_CALL_KW_NON_PY",
        "_CHECK_PERIODIC",
    ),
}

_GUARDS_BY_VARIANT = {
    "keyword-python": (
        ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", ()),
        ("_CHECK_FUNCTION_VERSION_KW", "! PyFunction_Check ( callable_o )", ("oparg + 2",)),
        ("_CHECK_FUNCTION_VERSION_KW", "func -> func_version != func_version", ("oparg + 2",)),
        ("_CHECK_RECURSION_REMAINING", "tstate -> py_recursion_remaining <= 1", ()),
    ),
    "keyword-bound-method": (
        ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", ()),
        ("_CHECK_METHOD_VERSION_KW", "Py_TYPE ( callable_o ) != & PyMethod_Type", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyFunction_Check ( func )", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "( ( PyFunctionObject * ) func ) -> func_version != func_version", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyStackRef_IsNull ( null )", ("oparg + 2", "oparg + 1")),
    ),
    "keyword-bound-python": (
        ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", ()),
        ("_CHECK_METHOD_VERSION_KW", "Py_TYPE ( callable_o ) != & PyMethod_Type", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyFunction_Check ( func )", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "( ( PyFunctionObject * ) func ) -> func_version != func_version", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyStackRef_IsNull ( null )", ("oparg + 2", "oparg + 1")),
        ("_CHECK_RECURSION_REMAINING", "tstate -> py_recursion_remaining <= 1", ()),
    ),
    "keyword-python-implicit-stack": (
        ("_CHECK_PEP_523", "tstate -> interp -> eval_frame", ()),
        ("_CHECK_FUNCTION_VERSION_KW", "! PyFunction_Check ( callable_o )", ("oparg + 2",)),
        ("_CHECK_FUNCTION_VERSION_KW", "func -> func_version != func_version", ("oparg + 2",)),
        ("_CHECK_RECURSION_REMAINING", "tstate -> py_recursion_remaining <= 1", ()),
    ),
    "keyword-bound-method-implicit-stack": (
        ("_CHECK_PEP_523", "tstate -> interp -> eval_frame", ()),
        ("_CHECK_METHOD_VERSION_KW", "Py_TYPE ( callable_o ) != & PyMethod_Type", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyFunction_Check ( func )", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "( ( PyFunctionObject * ) func ) -> func_version != func_version", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyStackRef_IsNull ( null )", ("oparg + 2", "oparg + 1")),
    ),
    "keyword-bound-python-implicit-stack": (
        ("_CHECK_PEP_523", "tstate -> interp -> eval_frame", ()),
        ("_CHECK_METHOD_VERSION_KW", "Py_TYPE ( callable_o ) != & PyMethod_Type", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyFunction_Check ( func )", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "( ( PyFunctionObject * ) func ) -> func_version != func_version", ("oparg + 2", "oparg + 1")),
        ("_CHECK_METHOD_VERSION_KW", "! PyStackRef_IsNull ( null )", ("oparg + 2", "oparg + 1")),
        ("_CHECK_RECURSION_REMAINING", "tstate -> py_recursion_remaining <= 1", ()),
    ),
    "keyword-non-python": (
        ("_CHECK_IS_NOT_PY_CALLABLE_KW", "PyFunction_Check ( callable_o )", ("oparg + 2",)),
        ("_CHECK_IS_NOT_PY_CALLABLE_KW", "Py_TYPE ( callable_o ) == & PyMethod_Type", ("oparg + 2",)),
    ),
    "keyword-non-python-consuming": (
        ("_CHECK_IS_NOT_PY_CALLABLE_KW", "PyFunction_Check ( callable_o )", ("oparg + 2",)),
        ("_CHECK_IS_NOT_PY_CALLABLE_KW", "Py_TYPE ( callable_o ) == & PyMethod_Type", ("oparg + 2",)),
    ),
}

_EFFECTS_BY_VARIANT = {
    "keyword-python": (("_PY_FRAME_KW", "ERROR_IF", "temp == NULL", "python_exception"),),
    "keyword-bound-method": (("_PY_FRAME_KW", "ERROR_IF", "temp == NULL", "python_exception"),),
    "keyword-bound-python": (("_PY_FRAME_KW", "ERROR_IF", "temp == NULL", "python_exception"),),
    "keyword-python-implicit-stack": (("_PY_FRAME_KW", "ERROR_IF", "temp == NULL", "python_exception"),),
    "keyword-bound-method-implicit-stack": (("_PY_FRAME_KW", "ERROR_IF", "temp == NULL", "python_exception"),),
    "keyword-bound-python-implicit-stack": (("_PY_FRAME_KW", "ERROR_IF", "temp == NULL", "python_exception"),),
    "keyword-non-python": (
        ("_CALL_KW_NON_PY", "ERROR_IF", "res_o == NULL", "python_exception"),
        ("_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0", "python_exception"),
    ),
    "keyword-non-python-consuming": (
        ("_CALL_KW_NON_PY", "ERROR_IF", "true", "python_exception"),
        ("_CALL_KW_NON_PY", "ERROR_IF", "res_o == NULL", "python_exception"),
        ("_CHECK_PERIODIC", "ERROR_IF", "err != 0", "python_exception"),
    ),
}

_ACTION_BY_VARIANT = {
    "keyword-python": ("macro", ("func", "self", "args", "kwnames"), ()),
    "keyword-bound-method": ("macro", ("func", "self", "args", "kwnames"), ()),
    "keyword-bound-python": ("macro", ("func", "self", "args", "kwnames"), ()),
    "keyword-python-implicit-stack": ("macro", (), ()),
    "keyword-bound-method-implicit-stack": ("macro", (), ()),
    "keyword-bound-python-implicit-stack": ("macro", (), ()),
    "keyword-non-python": ("uop", ("callable", "self_or_null", "args", "kwnames"), ("res",)),
    "keyword-non-python-consuming": ("uop", ("callable", "self_or_null", "args", "kwnames"), ("res",)),
}


def validate_call_kw_rule(
    rule: Any, variant_id: str | None = None
) -> ExecutionEvidence:
    target = rule.name
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if variant_id is None:
        variants = tuple(
            variant
            for variant, expected in _PARTS_BY_VARIANT.items()
            if parts == expected
        )
        if len(variants) != 1:
            raise CacheConstructionError(
                f"CALL_KW structure does not select one variant: {target}"
            )
        variant_id = variants[0]
    if parts != _PARTS_BY_VARIANT.get(variant_id):
        raise CacheConstructionError(f"{target} expanded macro changed")
    if rule.family != "CALL_KW" or rule.deopt.target != "CALL_KW":
        raise CacheConstructionError(f"{target} family/deopt changed")

    guards = tuple(
        (guard.uop, guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if guards != _GUARDS_BY_VARIANT[variant_id]:
        raise CacheConstructionError(f"{target} execution guards changed")
    if any(exit_.classification != "specialization_guard" for exit_ in rule.exits):
        raise CacheConstructionError(f"{target} exit classification changed")

    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    if effects != _EFFECTS_BY_VARIANT[variant_id]:
        raise CacheConstructionError(f"{target} runtime effects changed")

    action = rule.fast_action
    expected_action = _ACTION_BY_VARIANT[variant_id]
    expected_uop = (
        f"macro:{target}"
        if expected_action[0] == "macro"
        else "_CALL_KW_NON_PY"
    )
    if (
        (action.kind, action.uop, action.inputs, action.outputs)
        != (expected_action[0], expected_uop, expected_action[1], expected_action[2])
        or action.trusted_contract
        != (
            f"trusted:macro:{target}"
            if expected_action[0] == "macro"
            else "trusted:uop:_CALL_KW_NON_PY"
        )
    ):
        raise CacheConstructionError(f"{target} fast action changed")
    fragments = (
        (
            "PyTuple_GET_SIZE ( kwnames_o )",
            "_PyEvalFramePushAndInit",
            "PyStackRef_CLOSE ( kwnames )",
            "tstate -> py_recursion_remaining --",
        )
        if not variant_id.startswith("keyword-non-python")
        else (
            (
                "STACKREFS_TO_PYOBJECTS (",
                "CONVERSION_FAILED ( args_o )",
                "PyObject_Vectorcall",
                "PyStackRef_CLOSE ( kwnames )",
                "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
                "DECREF_INPUTS ( )",
                "total_args ++",
                "ERROR_IF ( res_o == NULL )",
            )
            if variant_id == "keyword-non-python-consuming"
            else (
                "_Py_VectorCall_StackRefSteal",
                "total_args ++",
                "ERROR_IF ( res_o == NULL )",
            )
        )
    )
    for fragment in fragments:
        _require(action.body, fragment, target)

    return ExecutionEvidence(
        variant_id=variant_id,
        target=target,
        source_file=rule.source.file,
        source_line=rule.source.line,
        opcode=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=parts,
        guards=guards,
        runtime_effects=rule.runtime_effects,
        fast_action_kind=action.kind,
        fast_action_uop=action.uop,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
        has_recursion_guard=any(
            isinstance(part, UopPart)
            and part.name == "_CHECK_RECURSION_REMAINING"
            for part in rule.parts
        ),
    )


def _execution_evidence(
    session: Any, target: str, variant_id: str | None
) -> ExecutionEvidence:
    return validate_call_kw_rule(
        extract_from_session(session, target), variant_id
    )


def _generic_recursion_evidence(
    bytecode_tokens: list[Any], ceval_tokens: list[Any]
) -> GenericRecursionEvidence:
    generic_line, generic_tokens = _op_body(bytecode_tokens, "_DO_CALL_KW")
    generic = _render(generic_tokens)
    for fragment in (
        "_PyEvalFramePushAndInit",
        "DISPATCH_INLINED ( new_frame )",
        "_Py_VectorCallInstrumentation_StackRefSteal",
    ):
        _require(generic, fragment, "_DO_CALL_KW")

    frame_line, frame_tokens = _op_body(bytecode_tokens, "_PY_FRAME_KW")
    for fragment in (
        "PyTuple_GET_SIZE ( kwnames_o )",
        "_PyEvalFramePushAndInit",
        "ERROR_IF ( temp == NULL )",
    ):
        _require(_render(frame_tokens), fragment, "_PY_FRAME_KW")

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
    _require(enter, "_Py_CheckRecursiveCallPy ( tstate )", "_Py_EnterRecursivePy")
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


def _invalidation_evidence(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    function_source: Path | None = None,
) -> InvalidationEvidence:
    function = build_version_invalidation_report(
        cpython_root,
        bytecodes_source=bytecodes_source,
        function_source=function_source,
    ).function_invalidation
    mutators = tuple(mutator.function for mutator in function.mutators)
    expected = (
        "PyFunction_SetDefaults",
        "PyFunction_SetVectorcall",
        "PyFunction_SetKwDefaults",
        "PyFunction_SetClosure",
        "func_set_code",
        "func_set_defaults",
        "func_set_kwdefaults",
    )
    if mutators not in (expected, expected + ("func_clear",)):
        raise CacheConstructionError("CALL_KW function invalidation set changed")
    return InvalidationEvidence(
        source_file=function.source_file,
        clear_function=function.clear_function,
        clear_line=function.cleared_assignment.source_line,
        mutators=mutators,
    )


def build_call_kw_construction_report(
    cpython_root: Path,
) -> CallKwConstructionReport:
    session = analyze_cpython(cpython_root)
    paths = {
        "specialize": session.cpython_root / "Python" / "specialize.c",
        "bytecodes": session.cpython_root / "Python" / "bytecodes.c",
        "ceval_macros": session.cpython_root / "Python" / "ceval_macros.h",
        "layout": session.cpython_root / "Include" / "internal" / "pycore_code.h",
    }
    for path in paths.values():
        if not path.is_file():
            raise ExtractionError(f"missing CALL_KW source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    token_sets = {name: tokens(path) for name, path in paths.items()}
    layout, cache_size = _cache_layout(token_sets["layout"], "_PyCallCache")
    if tuple(
        (field.name, field.c_type, field.offset, field.size) for field in layout
    ) != (
        ("counter", "_Py_BackoffCounter", 0, 1),
        ("func_version", "uint16_t", 1, 2),
    ) or cache_size != 3:
        raise CacheConstructionError("_PyCallCache layout changed")

    installation_report = build_installation_report(session.cpython_root)
    targets = _discover_call_kw_targets(installation_report)
    roles = (
        (targets.python, "keyword-python"),
        (targets.bound_method, "keyword-bound-method"),
        (targets.non_python, None),
    )
    execution = tuple(
        _execution_evidence(session, target, variant)
        for target, variant in roles
    )
    by_variant = {item.variant_id: item for item in execution}
    if not by_variant["keyword-python"].has_recursion_guard:
        raise CacheConstructionError(
            f"{targets.python} lost recursion guard"
        )
    if by_variant["keyword-bound-method"].has_recursion_guard:
        raise CacheConstructionError(
            f"{targets.bound_method} gained recursion guard; refutation is stale"
        )

    return CallKwConstructionReport(
        schema_version=CALL_KW_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        targets=targets,
        cache_layout_source="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        installer=_installation_evidence(
            token_sets["specialize"], installation_report, targets
        ),
        generic_recursion=_generic_recursion_evidence(
            token_sets["bytecodes"], token_sets["ceval_macros"]
        ),
        execution=execution,
        invalidation=_invalidation_evidence(session.cpython_root),
        verification_results=(
            VerificationResult(
                target=targets.python,
                status="proved",
                theorem="CPythonCallKw.call_kw_py_refinement",
                reason=None,
                missing_source_guard=None,
                counterexample_theorem=None,
            ),
            VerificationResult(
                target=targets.bound_method,
                status="refuted",
                theorem="CPythonCallKw.call_kw_bound_method_refinement_in_safe_region",
                reason=(
                    "the extracted guard admits recursion_remaining = 0, while "
                    "generic inline entry raises RecursionError and specialized "
                    "_PUSH_FRAME does not check before entering"
                ),
                missing_source_guard="_CHECK_RECURSION_REMAINING",
                counterexample_theorem=(
                    "CPythonCallKw."
                    "call_kw_bound_method_extracted_guard_not_sufficient_for_refinement"
                ),
            ),
            VerificationResult(
                target=targets.non_python,
                status="proved",
                theorem="CPythonCallKw.call_kw_non_py_refinement",
                reason=None,
                missing_source_guard=None,
                counterexample_theorem=None,
            ),
        ),
        remaining_trusted_contracts=(
            "matching function versions preserve default Python vectorcall and the eventual _PyEvalFramePushAndInit outcome",
            "with monitoring inactive, raw keyword vectorcall and the generic instrumentation-aware keyword vectorcall have the same result or Python exception",
            "the bytecode verifier supplies an exact tuple kwnames operand whose size does not exceed the supplied argument count",
            "reference ownership, allocation failure, free-threaded mode, tracing/profiling, Tier 2/JIT, signals, and C stack exhaustion remain outside the current profile",
        ),
    )
