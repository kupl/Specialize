from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from .cache_construction import CacheConstructionError
from .extractor import analyze_cpython, extract_from_session
from .final_rules_construction import RuleEvidence, _require, _rule
from .installations import build_installation_report


CALL_ALLOC_INIT_CONSTRUCTION_SCHEMA_VERSION = 1
TARGET = "CALL_ALLOC_AND_ENTER_INIT"


@dataclass(frozen=True)
class CallAllocInitConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    protocol: str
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


def build_call_alloc_init_construction_report(
    cpython_root: Path,
) -> CallAllocInitConstructionReport:
    """Build CALL_ALLOC_AND_ENTER_INIT evidence without touching other rules."""

    session = analyze_cpython(cpython_root)
    bytecodes = (session.cpython_root / "Python/bytecodes.c").read_text()
    specialize = (session.cpython_root / "Python/specialize.c").read_text()
    typeobject = (session.cpython_root / "Objects/typeobject.c").read_text()
    call = extract_from_session(session, TARGET)
    parts = tuple(getattr(part, "name", "flush") for part in call.parts)

    retained_parts = (
        "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523", "_CHECK_OBJECT",
        "_CHECK_RECURSION_REMAINING", "_ALLOCATE_OBJECT",
        "_CREATE_INIT_FRAME", "_PUSH_FRAME",
    )
    consuming_parts = (
        "unused/1", "_CHECK_PEP_523", "_CHECK_AND_ALLOCATE_OBJECT",
        "_CREATE_INIT_FRAME", "_PUSH_FRAME",
    )
    if parts == retained_parts:
        protocol = "retained-split-guards"
        expected_guards = (
            "IS_PEP523_HOOKED ( tstate )",
            "! PyStackRef_IsNull ( self_or_null )",
            "! PyType_Check ( callable_o )",
            "FT_ATOMIC_LOAD_UINT32_RELAXED ( tp -> tp_version_tag ) != type_version",
            "tstate -> py_recursion_remaining <= 1",
            "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize + _Py_InitCleanup . co_framesize )",
        )
        expected_effects = (
            "_ALLOCATE_OBJECT:ERROR_NO_POP:python_exception",
            "_CREATE_INIT_FRAME:ERROR_NO_POP:python_exception",
        )
    elif parts == consuming_parts:
        protocol = "consuming-inline-guards"
        expected_guards = (
            "tstate -> interp -> eval_frame",
            "! PyStackRef_IsNull ( self_or_null )",
            "! PyType_Check ( callable_o )",
            "FT_ATOMIC_LOAD_UINT32_RELAXED ( tp -> tp_version_tag ) != type_version",
            "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize + _Py_InitCleanup . co_framesize )",
        )
        expected_effects = (
            "_CHECK_AND_ALLOCATE_OBJECT:ERROR_NO_POP:python_exception",
            "_CREATE_INIT_FRAME:ERROR_NO_POP:python_exception",
        )
    else:
        raise CacheConstructionError(
            f"{TARGET} macro expansion changed: {parts}"
        )
    call_evidence = _rule(
        call, parts, expected_guards, expected_effects
    )

    call_installer = (
        "get_init_for_simple_managed_python_class(tp, &tp_version)",
        "_PyType_CacheInitForSpecialization(",
        "write_u32(cache->func_version, tp_version)",
        "specialize(instr, CALL_ALLOC_AND_ENTER_INIT)",
    )
    _require(specialize, call_installer, f"{TARGET} installer")
    installation_report = build_installation_report(cpython_root)
    call_paths = tuple(
        (site, provenance)
        for site in installation_report.sites
        for provenance in site.target_provenance
        if provenance.target == TARGET
    )
    if len(call_paths) != 1:
        raise CacheConstructionError(f"{TARGET} installation path count changed")
    call_site, _ = call_paths[0]
    if (
        call_site.source_file != "Python/specialize.c"
        or call_site.function != "specialize_class_call"
        or call_site.resolution != "direct"
    ):
        raise CacheConstructionError(f"{TARGET} installation route changed")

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

    return CallAllocInitConstructionReport(
        schema_version=CALL_ALLOC_INIT_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        protocol=protocol,
        call_alloc_init=call_evidence,
        call_installation_source_file=call_site.source_file,
        call_installation_function=call_site.function,
        call_installation_line=call_site.source_line,
        call_installer_fragments=call_installer,
        type_cache_fragments=type_cache,
        init_cleanup_fragments=cleanup,
        remaining_trusted_contracts=(
            "the cached Python __init__, GenericAlloc, frame execution, and EXIT_INIT_CHECK shim have the same completion as generic type_call",
            "allocation failure, reference counting, free-threaded mode, monitoring, signals, and Tier 2/JIT are outside the selected profile",
        ),
    )
