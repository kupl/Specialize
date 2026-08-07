from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import re

from .cache_construction import CacheConstructionError
from .extractor import analyze_cpython, extract_from_session
from .installations import build_installation_report


@dataclass(frozen=True)
class RuleEvidence:
    target: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[str, ...]
    effects: tuple[str, ...]
    trusted_contract: str


@dataclass(frozen=True)
class FinalRulesReport:
    schema_version: int
    cpython_version: str
    commit: str
    binary_extend: RuleEvidence
    descriptor_count: int
    descriptor_rows: tuple[str, ...]
    descriptor_installer_fragments: tuple[str, ...]
    call_alloc_init: RuleEvidence
    call_installation_source_file: str
    call_installation_function: str
    call_installation_line: int
    call_installer_fragments: tuple[str, ...]
    type_cache_fragments: tuple[str, ...]
    init_cleanup_fragments: tuple[str, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self):
        return asdict(self)


def _require(text: str, fragments: tuple[str, ...], owner: str) -> None:
    for fragment in fragments:
        if fragment not in text:
            raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _rule(rule, expected_parts: tuple[str, ...], expected_guards: tuple[str, ...],
          expected_effects: tuple[str, ...]) -> RuleEvidence:
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    guards = tuple(guard.condition for guard in rule.guards)
    effects = tuple(
        f"{effect.uop}:{effect.primitive}:{effect.classification}"
        for effect in rule.runtime_effects
    )
    if rule.family not in {"BINARY_OP", "CALL"} or rule.deopt.target != rule.family:
        raise CacheConstructionError(f"{rule.name} family/deopt changed")
    if parts != expected_parts:
        raise CacheConstructionError(f"{rule.name} macro expansion changed: {parts}")
    if guards != expected_guards:
        raise CacheConstructionError(f"{rule.name} guards changed: {guards}")
    if effects != expected_effects:
        raise CacheConstructionError(f"{rule.name} effects changed: {effects}")
    return RuleEvidence(
        target=rule.name, source_file=rule.source.file, source_line=rule.source.line,
        opcode=rule.opcode, family=rule.family, deopt_target=rule.deopt.target,
        macro_parts=parts, guards=guards, effects=effects,
        trusted_contract=rule.fast_action.trusted_contract,
    )


def build_final_rules_report(cpython_root: Path) -> FinalRulesReport:
    session = analyze_cpython(cpython_root)
    bytecodes = (session.cpython_root / "Python/bytecodes.c").read_text()
    specialize = (session.cpython_root / "Python/specialize.c").read_text()
    typeobject = (session.cpython_root / "Objects/typeobject.c").read_text()

    binary = extract_from_session(session, "BINARY_OP_EXTEND")
    binary_evidence = _rule(
        binary,
        ("unused/1", "_GUARD_BINARY_OP_EXTEND", "unused/-4", "_BINARY_OP_EXTEND", "_POP_TOP", "_POP_TOP"),
        ("! match",),
        ("_BINARY_OP_EXTEND:ERROR_NO_POP:python_exception",),
    )
    _require(bytecodes, (
        "d->guard(left_o, right_o)", "Py_TYPE(left_o) == d->lhs_type",
        "d->action(left_o, right_o)", "macro(BINARY_OP_EXTEND)",
        "_PyEval_BinaryOps[oparg](lhs_o, rhs_o)",
    ), "BINARY_OP_EXTEND execution/generic")
    table_match = re.search(
        r"static _PyBinaryOpSpecializationDescr binaryop_extend_descrs\[\] = \{(.*?)\n\};",
        specialize, re.S)
    if table_match is None:
        raise CacheConstructionError("binaryop_extend_descrs table missing")
    rows = tuple(
        " ".join(match.group(1).split())
        for match in re.finditer(r"\{([^{}]+)\},", table_match.group(1))
    )
    if len(rows) != 40:
        raise CacheConstructionError(f"descriptor table size changed: {len(rows)}")
    binary_installer = (
        "binary_op_extended_specialization(lhs, rhs, oparg, &descr)",
        "specialize(instr, BINARY_OP_EXTEND)",
        "write_ptr(cache->external_cache, (void*)descr)",
    )
    _require(specialize, binary_installer, "BINARY_OP_EXTEND installer")

    call = extract_from_session(session, "CALL_ALLOC_AND_ENTER_INIT")
    call_evidence = _rule(
        call,
        ("_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523", "_CHECK_OBJECT",
         "_CHECK_RECURSION_REMAINING", "_ALLOCATE_OBJECT", "_CREATE_INIT_FRAME", "_PUSH_FRAME"),
        ("IS_PEP523_HOOKED ( tstate )", "! PyStackRef_IsNull ( self_or_null )",
         "! PyType_Check ( callable_o )",
         "FT_ATOMIC_LOAD_UINT32_RELAXED ( tp -> tp_version_tag ) != type_version",
         "tstate -> py_recursion_remaining <= 1",
         "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize + _Py_InitCleanup . co_framesize )"),
        ("_ALLOCATE_OBJECT:ERROR_NO_POP:python_exception",
         "_CREATE_INIT_FRAME:ERROR_NO_POP:python_exception"),
    )
    call_installer = (
        "get_init_for_simple_managed_python_class(tp, &tp_version)",
        "_PyType_CacheInitForSpecialization(",
        "write_u32(cache->func_version, tp_version)",
        "specialize(instr, CALL_ALLOC_AND_ENTER_INIT)",
    )
    _require(specialize, call_installer, "CALL_ALLOC_AND_ENTER_INIT installer")
    installation_report = build_installation_report(cpython_root)
    call_paths = tuple(
        (site, provenance)
        for site in installation_report.sites
        for provenance in site.target_provenance
        if provenance.target == "CALL_ALLOC_AND_ENTER_INIT"
    )
    if len(call_paths) != 1:
        raise CacheConstructionError(
            "CALL_ALLOC_AND_ENTER_INIT installation path count changed"
        )
    call_site, _ = call_paths[0]
    if (
        call_site.source_file != "Python/specialize.c"
        or call_site.function != "specialize_class_call"
        or call_site.resolution != "direct"
    ):
        raise CacheConstructionError(
            "CALL_ALLOC_AND_ENTER_INIT installation route changed"
        )
    type_cache = (
        "tp_version_tag == tp_version",
        "FT_ATOMIC_STORE_PTR_RELEASE(type->_spec_cache.init, init)",
    )
    _require(typeobject, type_cache, "type init specialization cache")
    cleanup = (
        "EXIT_INIT_CHECK, 0", "RETURN_VALUE, 0",
        "__init__() should return None", "PyType_GenericAlloc(tp, 0)",
        "FT_ATOMIC_LOAD_PTR_ACQUIRE(cls->_spec_cache.init)",
    )
    _require(specialize + bytecodes, cleanup, "init cleanup execution")

    return FinalRulesReport(
        schema_version=1, cpython_version=session.cpython_version, commit=session.commit,
        binary_extend=binary_evidence, descriptor_count=len(rows), descriptor_rows=rows,
        descriptor_installer_fragments=binary_installer,
        call_alloc_init=call_evidence, call_installer_fragments=call_installer,
        call_installation_source_file=call_site.source_file,
        call_installation_function=call_site.function,
        call_installation_line=call_site.source_line,
        type_cache_fragments=type_cache, init_cleanup_fragments=cleanup,
        remaining_trusted_contracts=(
            "each descriptor action has the same Python-level completion as _PyEval_BinaryOps[oparg] when its extracted guard holds",
            "the cached Python __init__, GenericAlloc, frame execution, and EXIT_INIT_CHECK shim have the same completion as generic type_call",
            "allocation failure, reference counting, free-threaded mode, monitoring, signals, and Tier 2/JIT are outside the selected profile",
        ),
    )
