from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _matching,
    _op_body,
    _render,
    _significant,
    _split_arguments,
)
from .extractor import ExtractionError, analyze_cpython
from .installations import BranchFact, build_installation_report


LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION = 1
INSTALL_FUNCTION = "_Py_Specialize_LoadSuperAttr"
ATTR_TARGET = "LOAD_SUPER_ATTR_ATTR"
METHOD_TARGET = "LOAD_SUPER_ATTR_METHOD"
EXPECTED_PATHS = {
    ATTR_TARGET: (("load_method", False),),
    METHOD_TARGET: (("load_method", True),),
}


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class CompilerEvidence:
    source_file: str
    optimize_function: str
    optimize_function_line: int
    excludes_dunder_class: bool
    requires_global_implicit_super: bool
    accepts_exactly_zero_or_two_args: bool
    method_function: str
    method_function_line: int
    method_emits_following_call: bool
    encoding_function: str
    encoding_function_line: int
    attr_low_bits: int
    method_low_bits: int


@dataclass(frozen=True)
class GenericStepEvidence:
    source_file: str
    op: str
    source_line: int
    constructs_super_with_vectorcall: bool
    gets_attribute_from_super_object: bool
    models_python_exception: bool
    pushes_null_conditionally: bool
    push_null_line: int


@dataclass(frozen=True)
class FastStepEvidence:
    target: str
    guard_op: str
    guard_line: int
    action_op: str
    action_line: int
    checks_exact_global_super: bool
    checks_class_is_type: bool
    calls_direct_super_lookup: bool
    passes_method_found_pointer_conditionally: bool
    returns_self_or_null_call_shape: bool
    error_primitive: str


@dataclass(frozen=True)
class SuperProtocolEvidence:
    source_file: str
    lookup_function: str
    lookup_function_line: int
    lookup_calls_supercheck: bool
    lookup_calls_do_super_lookup: bool
    do_lookup_function_line: int
    method_descriptor_flag_checked: bool
    descriptor_get_called: bool
    generic_getattr_fallback: bool
    getattro_function_line: int
    getattro_special_cases_dunder_class: bool


@dataclass(frozen=True)
class LoadSuperAttrConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    bytecode_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    compiler: CompilerEvidence
    generic_step: GenericStepEvidence
    attr_fast_step: FastStepEvidence
    method_fast_step: FastStepEvidence
    super_protocol: SuperProtocolEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _require_fragment(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(
            f"{owner} source fragment changed: {fragment}"
        )


def _dsl_body(
    tokens: list[Any], declaration: str, name: str
) -> tuple[int, list[Any]]:
    matches: list[tuple[int, list[Any]]] = []
    for index, token in enumerate(tokens[:-2]):
        if token.text != declaration or tokens[index + 1].text != "(":
            continue
        signature_close = _matching(tokens, index + 1, "(", ")")
        arguments = _split_arguments(tokens[index + 2 : signature_close])
        if not arguments or _render(arguments[0]) != name:
            continue
        body_open = signature_close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        matches.append(
            (tokens[index + 2].line, tokens[body_open + 1 : body_close])
        )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {declaration} definition {name}, got {len(matches)}"
        )
    return matches[0]


def _installation_paths(cpython_root: Path, body_tokens: list[Any]) -> tuple[InstallationPath, ...]:
    body = _render(body_tokens)
    for fragment in (
        "global_super != ( PyObject * ) & PySuper_Type",
        "! PyType_Check ( cls )",
        "uint8_t load_code = load_method ? LOAD_SUPER_ATTR_METHOD : LOAD_SUPER_ATTR_ATTR",
        "specialize ( instr , load_code )",
        "unspecialize ( instr )",
    ):
        _require_fragment(body, fragment, INSTALL_FUNCTION)

    report = build_installation_report(cpython_root)
    candidates = [
        site
        for site in report.sites
        if site.function == INSTALL_FUNCTION
        and set(site.target_candidates) == {ATTR_TARGET, METHOD_TARGET}
    ]
    if len(candidates) != 1:
        raise CacheConstructionError(
            f"expected one LOAD_SUPER_ATTR installation site, got {len(candidates)}"
        )
    site = candidates[0]
    if site.resolution != "dataflow" or site.source_file != "Python/specialize.c":
        raise CacheConstructionError("LOAD_SUPER_ATTR target resolution changed")
    provenances = {provenance.target: provenance for provenance in site.target_provenance}
    if set(provenances) != set(EXPECTED_PATHS):
        raise CacheConstructionError("LOAD_SUPER_ATTR target provenance changed")

    result = []
    for target in (ATTR_TARGET, METHOD_TARGET):
        provenance = provenances[target]
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        if actual != EXPECTED_PATHS[target]:
            raise CacheConstructionError(f"{target} selector path changed: {actual}")
        result.append(
            InstallationPath(
                target=target,
                source_line=site.source_line,
                branch_facts=provenance.branch_facts,
            )
        )
    return tuple(result)


def _compiler_evidence(tokens: list[Any]) -> CompilerEvidence:
    optimize_tokens = _function_body(tokens, "can_optimize_super_call")
    optimize = _render(optimize_tokens)
    for fragment in (
        '_PyUnicode_EqualToASCIIString ( attr -> v . Attribute . attr , "__class__" )',
        "scope != GLOBAL_IMPLICIT",
        "if ( num_args == 2 )",
        "if ( num_args != 0 )",
    ):
        _require_fragment(optimize, fragment, "can_optimize_super_call")

    method_tokens = _function_body(tokens, "maybe_optimize_method_call")
    method = _render(method_tokens)
    for fragment in (
        "LOAD_SUPER_METHOD : LOAD_ZERO_SUPER_METHOD",
        "ADDOP_I ( c , loc , CALL , argsl )",
        "ADDOP_I ( c , loc , CALL_KW , argsl + kwdsl )",
    ):
        _require_fragment(method, fragment, "maybe_optimize_method_call")

    encoding_tokens = _function_body(tokens, "codegen_addop_name")
    encoding = _render(encoding_tokens)
    for fragment in (
        "if ( opcode == LOAD_SUPER_ATTR ) { shift = 2 ; low = 2 ; }",
        "if ( opcode == LOAD_SUPER_METHOD ) { opcode = LOAD_SUPER_ATTR ; shift = 2 ; low = 3 ; }",
    ):
        _require_fragment(encoding, fragment, "codegen_addop_name")

    return CompilerEvidence(
        source_file="Python/codegen.c",
        optimize_function="can_optimize_super_call",
        optimize_function_line=optimize_tokens[0].line,
        excludes_dunder_class=True,
        requires_global_implicit_super=True,
        accepts_exactly_zero_or_two_args=True,
        method_function="maybe_optimize_method_call",
        method_function_line=method_tokens[0].line,
        method_emits_following_call=True,
        encoding_function="codegen_addop_name",
        encoding_function_line=encoding_tokens[0].line,
        attr_low_bits=2,
        method_low_bits=3,
    )


def _generic_step(tokens: list[Any]) -> GenericStepEvidence:
    source_line, body_tokens = _op_body(tokens, "_LOAD_SUPER_ATTR")
    body = _render(body_tokens)
    for fragment in (
        "super = PyObject_Vectorcall ( global_super , stack , oparg & 2 , NULL )",
        "PyObject * attr_o = PyObject_GetAttr ( super , name )",
        "ERROR_IF ( super == NULL )",
        "ERROR_IF ( attr_o == NULL )",
    ):
        _require_fragment(body, fragment, "_LOAD_SUPER_ATTR")
    push_line, push_tokens = _op_body(tokens, "_PUSH_NULL_CONDITIONAL")
    _require_fragment(
        _render(push_tokens),
        "null [ 0 ] = PyStackRef_NULL",
        "_PUSH_NULL_CONDITIONAL",
    )
    return GenericStepEvidence(
        source_file="Python/bytecodes.c",
        op="_LOAD_SUPER_ATTR",
        source_line=source_line,
        constructs_super_with_vectorcall=True,
        gets_attribute_from_super_object=True,
        models_python_exception=True,
        pushes_null_conditionally=True,
        push_null_line=push_line,
    )


def _fast_steps(tokens: list[Any]) -> tuple[FastStepEvidence, FastStepEvidence]:
    attr_line, attr_tokens = _dsl_body(tokens, "inst", ATTR_TARGET)
    attr = _render(attr_tokens)
    for fragment in (
        "EXIT_IF ( global_super != ( PyObject * ) & PySuper_Type )",
        "EXIT_IF ( ! PyType_Check ( class ) )",
        "_PySuper_Lookup ( ( PyTypeObject * ) class , self , name , NULL )",
        "ERROR_IF ( attr == NULL )",
    ):
        _require_fragment(attr, fragment, ATTR_TARGET)

    guard_line, guard_tokens = _op_body(tokens, "_GUARD_LOAD_SUPER_ATTR_METHOD")
    guard = _render(guard_tokens)
    for fragment in (
        "EXIT_IF ( global_super != ( PyObject * ) & PySuper_Type )",
        "EXIT_IF ( ! PyType_Check ( class ) )",
    ):
        _require_fragment(guard, fragment, "_GUARD_LOAD_SUPER_ATTR_METHOD")

    method_line, method_tokens = _op_body(tokens, "_LOAD_SUPER_ATTR_METHOD")
    method = _render(method_tokens)
    for fragment in (
        "Py_TYPE ( self ) -> tp_getattro == PyObject_GenericGetAttr ? method_found_ptr : NULL",
        "if ( attr_o == NULL ) { ERROR_NO_POP ( ) ; }",
        "if ( method_found ) { self_or_null = self_st",
        "self_or_null = PyStackRef_NULL",
    ):
        _require_fragment(method, fragment, "_LOAD_SUPER_ATTR_METHOD")

    return (
        FastStepEvidence(
            target=ATTR_TARGET,
            guard_op=ATTR_TARGET,
            guard_line=attr_line,
            action_op=ATTR_TARGET,
            action_line=attr_line,
            checks_exact_global_super=True,
            checks_class_is_type=True,
            calls_direct_super_lookup=True,
            passes_method_found_pointer_conditionally=False,
            returns_self_or_null_call_shape=False,
            error_primitive="ERROR_IF",
        ),
        FastStepEvidence(
            target=METHOD_TARGET,
            guard_op="_GUARD_LOAD_SUPER_ATTR_METHOD",
            guard_line=guard_line,
            action_op="_LOAD_SUPER_ATTR_METHOD",
            action_line=method_line,
            checks_exact_global_super=True,
            checks_class_is_type=True,
            calls_direct_super_lookup=True,
            passes_method_found_pointer_conditionally=True,
            returns_self_or_null_call_shape=True,
            error_primitive="ERROR_NO_POP",
        ),
    )


def _super_protocol(tokens: list[Any]) -> SuperProtocolEvidence:
    lookup_tokens = _function_body(tokens, "_PySuper_Lookup")
    lookup = _render(lookup_tokens)
    for fragment in (
        "PyTypeObject * su_obj_type = supercheck ( su_type , su_obj )",
        "do_super_lookup ( NULL , su_type , su_obj , su_obj_type , name , method )",
    ):
        _require_fragment(lookup, fragment, "_PySuper_Lookup")

    do_tokens = _function_body(tokens, "do_super_lookup")
    do_lookup = _render(do_tokens)
    for fragment in (
        "method && _PyType_HasFeature ( Py_TYPE ( res ) , Py_TPFLAGS_METHOD_DESCRIPTOR )",
        "res2 = f ( res",
        "res = PyObject_GenericGetAttr ( ( PyObject * ) su , name )",
    ):
        _require_fragment(do_lookup, fragment, "do_super_lookup")

    getattro_tokens = _function_body(tokens, "super_getattro")
    getattro = _render(getattro_tokens)
    for fragment in (
        "_PyUnicode_Equal ( name , & _Py_ID ( __class__ ) )",
        "return PyObject_GenericGetAttr ( self , name )",
        "return do_super_lookup ( su , su -> type , su -> obj , su -> obj_type , name , NULL )",
    ):
        _require_fragment(getattro, fragment, "super_getattro")

    return SuperProtocolEvidence(
        source_file="Objects/typeobject.c",
        lookup_function="_PySuper_Lookup",
        lookup_function_line=lookup_tokens[0].line,
        lookup_calls_supercheck=True,
        lookup_calls_do_super_lookup=True,
        do_lookup_function_line=do_tokens[0].line,
        method_descriptor_flag_checked=True,
        descriptor_get_called=True,
        generic_getattr_fallback=True,
        getattro_function_line=getattro_tokens[0].line,
        getattro_special_cases_dunder_class=True,
    )


def build_load_super_attr_construction_report(
    cpython_root: Path,
) -> LoadSuperAttrConstructionReport:
    session = analyze_cpython(cpython_root)
    paths = {
        "specialize": session.cpython_root / "Python" / "specialize.c",
        "bytecodes": session.cpython_root / "Python" / "bytecodes.c",
        "codegen": session.cpython_root / "Python" / "codegen.c",
        "typeobject": session.cpython_root / "Objects" / "typeobject.c",
    }
    for path in paths.values():
        if not path.is_file():
            raise ExtractionError(f"missing LOAD_SUPER_ATTR source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    token_sets = {name: tokens(path) for name, path in paths.items()}
    attr_fast, method_fast = _fast_steps(token_sets["bytecodes"])
    return LoadSuperAttrConstructionReport(
        schema_version=LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        bytecode_source_file="Python/bytecodes.c",
        installation_function=INSTALL_FUNCTION,
        installation_paths=_installation_paths(
            cpython_root,
            _function_body(token_sets["specialize"], INSTALL_FUNCTION),
        ),
        compiler=_compiler_evidence(token_sets["codegen"]),
        generic_step=_generic_step(token_sets["bytecodes"]),
        attr_fast_step=attr_fast,
        method_fast_step=method_fast,
        super_protocol=_super_protocol(token_sets["typeobject"]),
        remaining_trusted_contracts=(
            "for compiler-certified names other than __class__, exact PySuper_Type construction plus PyObject_GetAttr has the same value, descriptor events, and Python exception as _PySuper_Lookup",
            "method-descriptor deferred binding (callable,self) and eager binding (bound_callable,NULL) have the same behavior in the compiler-certified following CALL or CALL_KW context",
            "supercheck, MRO lifetime, descriptor implementation details, allocation failure, reference counting, free-threaded interference, tracing, profiling, Tier 2/JIT, signals, and C stack exhaustion are outside the current profile",
        ),
    )
