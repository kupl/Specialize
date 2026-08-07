from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact, build_installation_report
from .ir import RuntimeEffect


CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION = 1
JUMP_NO_JIT = "JUMP_BACKWARD_NO_JIT"
JUMP_JIT = "JUMP_BACKWARD_JIT"
RESUME_CHECK = "RESUME_CHECK"
RESUME_CHECK_JIT = "RESUME_CHECK_JIT"
TARGETS = (JUMP_NO_JIT, JUMP_JIT, RESUME_CHECK, RESUME_CHECK_JIT)


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    resolution: str
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class InstructionEvidence:
    target: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    trusted_contract: str


@dataclass(frozen=True)
class GenericInstructionEvidence:
    name: str
    source_line: int
    macro_parts: tuple[str, ...]
    source_fragments: tuple[str, ...]


@dataclass(frozen=True)
class JitEvidence:
    source_file: str
    uop: str
    source_line: int
    checks_backoff_counter: bool
    excludes_active_jit_tracing: bool
    excludes_existing_executor: bool
    calls_try_initialize_tracing: bool
    enters_tracing_on_success: bool
    restarts_or_advances_counter: bool


@dataclass(frozen=True)
class ControlFlowConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    bytecode_source_file: str
    specialization_source_file: str
    installations: tuple[InstallationPath, ...]
    execution: tuple[InstructionEvidence, ...]
    generic_instructions: tuple[GenericInstructionEvidence, ...]
    jit: JitEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_EXPECTED_PARTS = {
    JUMP_NO_JIT: (
        "unused/1",
        "_CHECK_PERIODIC",
        "_JUMP_BACKWARD_NO_INTERRUPT",
    ),
    JUMP_JIT: (
        "unused/1",
        "_CHECK_PERIODIC",
        "_JUMP_BACKWARD_NO_INTERRUPT",
        "_JIT",
    ),
    RESUME_CHECK: ("unused/1", "_RESUME_CHECK"),
    RESUME_CHECK_JIT: ("unused/1", "_RESUME_CHECK", "_JIT"),
}

_RESUME_GUARDS = (
    ("_RESUME_CHECK", "_Py_emscripten_signal_clock == 0"),
    ("_RESUME_CHECK", "eval_breaker != version"),
    (
        "_RESUME_CHECK",
        "frame -> tlbc_index != ( ( _PyThreadStateImpl * ) tstate ) -> tlbc_index",
    ),
)


def _require(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _instruction_parts(session: Any, name: str) -> tuple[Any, tuple[str, ...], str]:
    try:
        instruction = session.analysis.instructions[name]
    except KeyError as error:
        raise CacheConstructionError(f"missing control instruction: {name}") from error
    parts = tuple(getattr(part, "name", "flush") for part in instruction.parts)
    body = " ".join(
        " ".join(token.text for token in part.body.tokens())
        for part in instruction.parts
        if hasattr(part, "body")
    )
    return instruction, parts, body


def validate_control_flow_rule(rule: Any) -> InstructionEvidence:
    if rule.name not in TARGETS:
        raise CacheConstructionError(f"unexpected control-flow target: {rule.name}")
    expected_family = "JUMP_BACKWARD" if rule.name.startswith("JUMP_") else "RESUME"
    if rule.family != expected_family or rule.deopt.target != expected_family:
        raise CacheConstructionError(f"{rule.name} family/deopt changed")
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if parts != _EXPECTED_PARTS[rule.name]:
        raise CacheConstructionError(f"{rule.name} expanded macro changed")

    guards = tuple((guard.uop, guard.condition) for guard in rule.guards)
    expected_guards = () if rule.name.startswith("JUMP_") else _RESUME_GUARDS
    if guards != expected_guards:
        raise CacheConstructionError(f"{rule.name} execution guards changed")
    if any(exit_.classification != "specialization_guard" for exit_ in rule.exits):
        raise CacheConstructionError(f"{rule.name} exit classification changed")

    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    expected_effects = (
        (("_CHECK_PERIODIC", "ERROR_IF", "err != 0", "python_exception"),)
        if rule.name.startswith("JUMP_")
        else ()
    )
    if effects != expected_effects:
        raise CacheConstructionError(f"{rule.name} runtime effects changed")

    action = rule.fast_action
    expected_action = (
        ("uop", "_RESUME_CHECK", "trusted:uop:_RESUME_CHECK")
        if rule.name == RESUME_CHECK
        else (
            "macro",
            f"macro:{rule.name}",
            f"trusted:macro:{rule.name}",
        )
    )
    if (
        (action.kind, action.uop, action.trusted_contract) != expected_action
        or action.inputs
        or action.outputs
    ):
        raise CacheConstructionError(f"{rule.name} fast action changed")
    fragments = (
        ("check_periodics ( tstate )", "JUMPBY ( - oparg )")
        if rule.name.startswith("JUMP_")
        else ("eval_breaker != version", "frame -> tlbc_index !=")
    )
    for fragment in fragments:
        _require(action.body, fragment, rule.name)
    if rule.name in {JUMP_JIT, RESUME_CHECK_JIT}:
        _require(action.body, "_PyJit_TryInitializeTracing", rule.name)

    return InstructionEvidence(
        target=rule.name,
        source_line=rule.source.line,
        opcode=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=parts,
        guards=guards,
        runtime_effects=rule.runtime_effects,
        trusted_contract=action.trusted_contract,
    )


def _installation_paths(cpython_root: Path) -> tuple[InstallationPath, ...]:
    report = build_installation_report(cpython_root)
    expected = {
        JUMP_NO_JIT: (
            "Python/bytecodes.c",
            "_SPECIALIZE_JUMP_BACKWARD",
            "dataflow",
            (
                ("this_instr -> op . code == JUMP_BACKWARD", True),
                ("tstate -> interp -> jit", False),
            ),
        ),
        JUMP_JIT: (
            "Python/bytecodes.c",
            "_SPECIALIZE_JUMP_BACKWARD",
            "dataflow",
            (
                ("this_instr -> op . code == JUMP_BACKWARD", True),
                ("tstate -> interp -> jit", True),
            ),
        ),
        RESUME_CHECK: (
            "Python/specialize.c",
            "_Py_Specialize_Resume",
            "direct",
            (("tstate -> tracing == 0 && instr -> op . code == RESUME", True),),
        ),
        RESUME_CHECK_JIT: (
            "Python/specialize.c",
            "_Py_Specialize_Resume",
            "direct",
            (
                ("tstate -> tracing == 0 && instr -> op . code == RESUME", True),
                ("tstate -> interp -> jit", True),
                (
                    "co != NULL && PyCode_Check ( co ) && ( co -> co_flags & ( CO_GENERATOR | CO_COROUTINE | CO_ASYNC_GENERATOR ) ) == 0",
                    True,
                ),
            ),
        ),
    }
    paths: list[InstallationPath] = []
    for target in TARGETS:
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
        source_file, function, resolution, facts = expected[target]
        actual_facts = tuple(
            (fact.condition, fact.branch_taken) for fact in provenance.branch_facts
        )
        if (
            site.source_file != source_file
            or site.function != function
            or site.resolution != resolution
            or actual_facts != facts
        ):
            raise CacheConstructionError(f"{target} installation path changed")
        paths.append(
            InstallationPath(
                target=target,
                source_file=site.source_file,
                function=site.function,
                source_line=site.source_line,
                resolution=site.resolution,
                branch_facts=provenance.branch_facts,
            )
        )
    return tuple(paths)


def _generic_evidence(session: Any) -> tuple[GenericInstructionEvidence, ...]:
    expected = {
        "JUMP_BACKWARD": (
            (
                "unused/1",
                "_SPECIALIZE_JUMP_BACKWARD",
                "_CHECK_PERIODIC",
                "_JUMP_BACKWARD_NO_INTERRUPT",
            ),
            (
                "FT_ATOMIC_STORE_UINT8_RELAXED",
                "check_periodics ( tstate )",
                "JUMPBY ( - oparg )",
            ),
        ),
        "RESUME": (
            (
                "_LOAD_BYTECODE",
                "_MAYBE_INSTRUMENT",
                "_QUICKEN_RESUME",
                "_CHECK_PERIODIC_IF_NOT_YIELD_FROM",
            ),
            (
                "_PyEval_GetExecutableCode",
                "_Py_Instrument",
                "_Py_Specialize_Resume",
                "check_periodics ( tstate )",
            ),
        ),
    }
    result: list[GenericInstructionEvidence] = []
    for name, (expected_parts, fragments) in expected.items():
        instruction, parts, body = _instruction_parts(session, name)
        if parts != expected_parts:
            raise CacheConstructionError(f"generic {name} expanded macro changed")
        for fragment in fragments:
            _require(body, fragment, name)
        result.append(
            GenericInstructionEvidence(
                name=name,
                source_line=instruction.where.line,
                macro_parts=parts,
                source_fragments=fragments,
            )
        )
    return tuple(result)


def _jit_evidence(session: Any) -> JitEvidence:
    instruction, _, _ = _instruction_parts(session, JUMP_JIT)
    uops = [part for part in instruction.parts if getattr(part, "name", None) == "_JIT"]
    if len(uops) != 1:
        raise CacheConstructionError(f"expected one _JIT uop, got {len(uops)}")
    uop = uops[0]
    body = " ".join(token.text for token in uop.body.tokens())
    fragments = (
        "backoff_counter_triggers ( counter )",
        "! IS_JIT_TRACING ( )",
        "next_instr -> op . code != ENTER_EXECUTOR",
        "_PyJit_TryInitializeTracing",
        "ENTER_TRACING ( )",
        "restart_backoff_counter ( counter )",
        "ADVANCE_ADAPTIVE_COUNTER",
    )
    for fragment in fragments:
        _require(body, fragment, "_JIT")
    return JitEvidence(
        source_file="Python/bytecodes.c",
        uop="_JIT",
        source_line=uop.body.open.line,
        checks_backoff_counter=True,
        excludes_active_jit_tracing=True,
        excludes_existing_executor=True,
        calls_try_initialize_tracing=True,
        enters_tracing_on_success=True,
        restarts_or_advances_counter=True,
    )


def build_control_flow_construction_report(
    cpython_root: Path,
) -> ControlFlowConstructionReport:
    session = analyze_cpython(cpython_root)
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    bytecode_path = session.cpython_root / "Python" / "bytecodes.c"
    for path in (specialize_path, bytecode_path):
        if not path.is_file():
            raise ExtractionError(f"missing control-flow source: {path}")

    lexer = session.analyzer.lexer
    specialize_tokens = _significant(
        lexer.tokenize(specialize_path.read_text(), filename=str(specialize_path)),
        lexer,
    )
    resume_installer = _render(
        _function_body(specialize_tokens, "_Py_Specialize_Resume")
    )
    for fragment in (
        "tstate -> tracing == 0 && instr -> op . code == RESUME",
        "tstate -> interp -> jit",
        "CO_GENERATOR | CO_COROUTINE | CO_ASYNC_GENERATOR",
        "specialize ( instr , RESUME_CHECK_JIT )",
        "set_counter",
        "specialize ( instr , RESUME_CHECK )",
        "unspecialize ( instr )",
    ):
        _require(resume_installer, fragment, "_Py_Specialize_Resume")

    return ControlFlowConstructionReport(
        schema_version=CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        bytecode_source_file="Python/bytecodes.c",
        specialization_source_file="Python/specialize.c",
        installations=_installation_paths(session.cpython_root),
        execution=tuple(
            validate_control_flow_rule(extract_from_session(session, target))
            for target in TARGETS
        ),
        generic_instructions=_generic_evidence(session),
        jit=_jit_evidence(session),
        remaining_trusted_contracts=(
            "the bytecode verifier and instruction decoder establish oparg <= the current instruction offset for backward jumps",
            "matching eval-breaker/instrumentation/TLBC checks make the omitted generic RESUME maintenance observationally silent",
            "tier-2 tracing or executor entry has the same eventual Python-level outcome as continued tier-1 execution",
            "counter updates and opcode replacement are internal and unobservable at the selected contextual boundary",
            "free-threaded bytecode replacement and Emscripten signal-clock mutation are represented only by their extracted guards",
        ),
    )
