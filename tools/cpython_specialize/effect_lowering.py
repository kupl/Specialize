"""Lower CPython source and construction evidence into typed effects.

This module is the only P1 component allowed to inspect concrete helper or
opcode spellings.  ``effect_solver`` receives the resulting ``EffectProblem``
and therefore cannot special-case a CPython family.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping

from .effect_ir import (
    EFFECT_IR_SCHEMA_VERSION,
    AssumptionClass,
    AssumptionLedgerEntry,
    Effect,
    EffectKind,
    EffectPhase,
    EffectProblem,
    HelperEffectCatalogEntry,
    ProvenanceEdge,
    SourceEffectSummary,
    SourceSpan,
    digest,
    identified_effects,
    source_span,
)
from .extractor import ExtractionSession, _token_texts
from .ir import SpecializationRule, UopPart


class EffectLoweringError(RuntimeError):
    pass


_COMPARISON = re.compile(
    r"(?P<lhs>[A-Za-z_][A-Za-z0-9_]*(?:\s*->\s*[A-Za-z_][A-Za-z0-9_]*)?)"
    r"\s*(?P<op><=|>=|==|!=|<|>)\s*(?P<rhs>-?[0-9]+)"
)
_COUNTER_POST_DEC = re.compile(
    r"tstate\s*->\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*--\s*"
    r"(?P<op><=|>=|==|!=|<|>)\s*(?P<rhs>-?[0-9]+)"
)
_EXCEPTION = re.compile(r"PyExc_[A-Za-z_][A-Za-z0-9_]*")


def _opaque(namespace: str, value: str) -> str:
    return f"{namespace}:{sha256(value.encode()).hexdigest()[:20]}"


def _source_lines(root: Path, relative: str) -> list[str]:
    path = root / relative
    if not path.is_file():
        raise EffectLoweringError(f"missing source evidence: {relative}")
    return path.read_text(errors="replace").splitlines()


def _span(root: Path, relative: str, start: int, end: int | None = None) -> SourceSpan:
    lines = _source_lines(root, relative)
    finish = start if end is None else end
    if start < 1 or finish < start or finish > len(lines):
        raise EffectLoweringError(f"invalid source span {relative}:{start}-{finish}")
    return source_span(relative, "\n".join(lines[start - 1:finish]), start, finish)


def _function_span(root: Path, relative: str, name: str) -> tuple[str, SourceSpan]:
    lines = _source_lines(root, relative)
    start = next(
        (index for index, line in enumerate(lines) if name in line and "(" in line),
        None,
    )
    if start is None:
        raise EffectLoweringError(f"function {name} not found in {relative}")
    depth = 0
    opened = False
    end = start
    for index in range(start, len(lines)):
        line = lines[index]
        depth += line.count("{") - line.count("}")
        opened = opened or "{" in line
        end = index
        if opened and depth == 0:
            break
    text = "\n".join(lines[start:end + 1])
    return text, source_span(relative, text, start + 1, end + 1)


def build_helper_effect_catalog(cpython_root: Path) -> tuple[HelperEffectCatalogEntry, ...]:
    """Extract the generic counter transition and exception boundary.

    The concrete helper keys stay in this catalog.  Their effects use opaque
    IDs and are the only information subsequently exposed to the solver.
    """

    enter_text, enter_source = _function_span(
        cpython_root, "Python/ceval_macros.h", "_Py_EnterRecursivePy"
    )
    counter_match = _COUNTER_POST_DEC.search(enter_text)
    if counter_match is None:
        raise EffectLoweringError("generic counter helper shape drifted")
    field = counter_match.group("field")
    counter_id = _opaque("counter", field)
    threshold = int(counter_match.group("rhs"))

    check_text, check_source = _function_span(
        cpython_root, "Python/ceval.c", "_Py_CheckRecursiveCallPy"
    )
    exception_match = _EXCEPTION.search(check_text)
    if exception_match is None:
        raise EffectLoweringError("generic counter exception class not found")
    exception_id = _opaque("exception", exception_match.group())

    effects = identified_effects(
        (
            Effect(EffectKind.COUNTER_READ, EffectPhase.GENERIC, counter_id,
                   "before", source=enter_source),
            Effect(EffectKind.COUNTER_ADD, EffectPhase.GENERIC, counter_id,
                   "add", -1, source=enter_source),
            # C post-decrement compares the pre-state value.  The timing is
            # explicit so the solver derives, rather than guesses, a model.
            Effect(EffectKind.CONDITIONAL_RAISE, EffectPhase.GENERIC,
                   counter_id, f"pre-{_relation(counter_match.group('op'))}",
                   threshold, (exception_id,), enter_source),
            Effect(EffectKind.OBSERVABLE, EffectPhase.GENERIC, exception_id,
                   "when-raise", operands=(counter_id,), source=check_source),
            Effect(EffectKind.OBSERVABLE, EffectPhase.GENERIC,
                   _opaque("observation", "frame-entry"), "when-not-raise",
                   operands=(counter_id,), source=enter_source),
        )
    )
    semantic_hash = digest(
        {
            "source": [asdict(enter_source), asdict(check_source)],
            "effects": [asdict(effect) for effect in effects],
        }
    )
    return (
        HelperEffectCatalogEntry(
            extractor_key="_Py_EnterRecursivePy+_Py_CheckRecursiveCallPy",
            source=enter_source,
            effects=effects,
            semantic_sha256=semantic_hash,
        ),
    )


def _relation(operator: str) -> str:
    return {
        "<=": "le", "<": "lt", ">=": "ge", ">": "gt",
        "==": "eq", "!=": "ne",
    }[operator]


def _inverse_relation(operator: str) -> str:
    return {
        "<=": "gt", "<": "ge", ">=": "lt", ">": "le",
        "==": "ne", "!=": "eq",
    }[operator]


def _uop_text(session: ExtractionSession, part: UopPart) -> str:
    uop = session.analysis.uops.get(part.name)
    if uop is None:
        # Replicated uops may be keyed by their unprefixed generator name.
        uop = next(
            (candidate for candidate in session.analysis.uops.values()
             if candidate.name == part.name),
            None,
        )
    if uop is None:
        raise EffectLoweringError(f"missing uop body: {part.name}")
    return " ".join(_token_texts(uop))


def _part_span(part: UopPart, text: str) -> SourceSpan:
    return source_span("Python/bytecodes.c", text, part.source_line)


def _counter_guard(condition: str, counter_id: str, source: SourceSpan) -> tuple[Effect, Effect] | None:
    match = _COMPARISON.search(condition)
    if match is None or "->" not in match.group("lhs"):
        return None
    field = match.group("lhs").split("->")[-1].strip()
    if _opaque("counter", field) != counter_id:
        return None
    threshold = int(match.group("rhs"))
    exit_relation = _relation(match.group("op"))
    return (
        Effect(EffectKind.GUARD_PREDICATE, EffectPhase.GUARD, counter_id,
               _inverse_relation(match.group("op")), threshold, source=source),
        Effect(EffectKind.DEOPT, EffectPhase.GUARD, counter_id,
               exit_relation, threshold, source=source),
    )


def _guard_effect(condition: str, source: SourceSpan) -> tuple[Effect, Effect]:
    compact = " ".join(condition.split())
    lower = compact.lower()
    if "version" in lower and ("!=" in compact or "==" in compact):
        relation, exit_relation = ("version-eq", "version-ne") if "!=" in compact else ("version-ne", "version-eq")
        subject = _opaque("owner", compact.split("!=", 1)[0].split("==", 1)[0])
    elif "null" in lower:
        relation, exit_relation = ("not-null", "is-null") if "==" in compact else ("is-null", "not-null")
        subject = _opaque("location", compact)
    elif "valid" in lower:
        relation, exit_relation = "valid", "invalid"
        subject = _opaque("layout", compact.replace("!", ""))
    elif any(token in lower for token in ("type", "getattro", "method", "oparg")):
        relation, exit_relation = "selector-match", "selector-mismatch"
        subject = _opaque("selector", compact)
    else:
        relation, exit_relation = "predicate-holds", "predicate-fails"
        subject = _opaque("predicate", compact)
    return (
        Effect(EffectKind.GUARD_PREDICATE, EffectPhase.GUARD, subject,
               relation, True, source=source),
        Effect(EffectKind.DEOPT, EffectPhase.GUARD, subject,
               exit_relation, True, source=source),
    )


def _specialized_effects(
    session: ExtractionSession, rule: SpecializationRule
) -> tuple[tuple[Effect, ...], tuple[Effect, ...]]:
    effects: list[Effect] = []
    counter_ids: set[str] = set()
    for part in rule.parts:
        if not isinstance(part, UopPart):
            continue
        text = _uop_text(session, part)
        span = _part_span(part, text)
        for access in part.state_counter_accesses:
            field = access.target.rsplit("->", 1)[-1]
            counter_id = _opaque("counter", field)
            counter_ids.add(counter_id)
            effects.append(
                Effect(EffectKind.COUNTER_READ, EffectPhase.SPECIALIZED,
                       counter_id, access.access_kind, source=span)
            )
            if access.delta:
                effects.append(
                    Effect(EffectKind.COUNTER_ADD, EffectPhase.SPECIALIZED,
                           counter_id, "add", access.delta, source=span)
                )
        cache_ids: list[str] = []
        for cache in part.caches:
            cache_id = _opaque("cache-field", cache.name)
            cache_ids.append(cache_id)
            effects.append(
                Effect(EffectKind.CACHE_READ, EffectPhase.SPECIALIZED,
                       cache_id, "read", cache.size, source=span)
            )
        lower = text.lower()
        if "version" in lower:
            effects.append(
                Effect(EffectKind.VERSION_READ, EffectPhase.SPECIALIZED,
                       _opaque("owner", text), "current", source=span)
            )
        if cache_ids and any(word in lower for word in (
            "offset", "index", "entries", "value_ptr", "dk_", "ma_values"
        )):
            for cache_id in cache_ids:
                effects.append(
                    Effect(EffectKind.LAYOUT_READ, EffectPhase.SPECIALIZED,
                           _opaque("object", text), "at-cache-location",
                           operands=(cache_id,), source=span)
                )
        if any(word in text for word in (
            "_Lookup", "GetAttr", "LoadGlobal", "tp_descr_get", "method_found"
        )):
            effects.append(
                Effect(EffectKind.LOOKUP, EffectPhase.SPECIALIZED,
                       _opaque("container", text), "source-order",
                       operands=(_opaque("key", "name"),), source=span)
            )
        if any(word in lower for word in (
            "descr", "getattro", "method_found", "self_or_null"
        )):
            effects.append(
                Effect(EffectKind.DESCRIPTOR_ROUTE, EffectPhase.SPECIALIZED,
                       _opaque("type", text), "source-route",
                       operands=(_opaque("key", "name"),), source=span)
            )
        prepares_frame = any(word in lower for word in (
            "framepushandinit", "frame_pushunchecked", "frame_push"
        ))
        enters_frame = "current_frame" in lower or (
            "frame" in lower and any(access.delta < 0 for access in part.state_counter_accesses)
        )
        if prepares_frame or enters_frame:
            transition = _opaque("transition", text)
            relation = "enter" if enters_frame else "prepare"
            effects.append(
                Effect(EffectKind.UNCHECKED_TRANSITION,
                       EffectPhase.SPECIALIZED, transition, relation,
                       source=span)
            )
        if enters_frame:
            effects.extend(
                (
                    Effect(EffectKind.OBSERVABLE, EffectPhase.SPECIALIZED,
                           _opaque("observation", "frame-entry"), "always",
                           operands=(transition,), source=span),
                )
            )
        meaningful_outputs = tuple(
            slot.name for slot in part.stack.outputs
            if slot.name not in {"o", "unused", "null"}
        )
        if meaningful_outputs and any(
            effect.kind in {EffectKind.LAYOUT_READ, EffectKind.LOOKUP,
                            EffectKind.DESCRIPTOR_ROUTE}
            and effect.source == span for effect in effects
        ):
            relation = "method-pair" if len(meaningful_outputs) > 1 or "self_or_null" in lower else "value"
            effects.append(
                Effect(EffectKind.OBSERVABLE, EffectPhase.SPECIALIZED,
                       _opaque("observation", relation), relation,
                       operands=tuple(_opaque("output", item) for item in meaningful_outputs),
                       source=span)
            )

    guards: list[Effect] = []
    for exit_condition in rule.exits:
        span = _span(session.cpython_root, rule.source.file,
                     exit_condition.source_line)
        pair = None
        for counter_id in counter_ids:
            pair = _counter_guard(exit_condition.condition, counter_id, span)
            if pair is not None:
                break
        if pair is None:
            pair = _guard_effect(exit_condition.condition, span)
        guards.extend(pair)
    return identified_effects(effects), identified_effects(guards)


def _generic_instruction_effects(
    session: ExtractionSession, rule: SpecializationRule,
    specialized: tuple[Effect, ...],
    catalog: tuple[HelperEffectCatalogEntry, ...],
) -> tuple[Effect, ...]:
    effects: list[Effect] = []
    counter_subjects = {
        effect.subject for effect in specialized
        if effect.kind == EffectKind.COUNTER_ADD
    }
    has_transition = any(
        effect.kind == EffectKind.UNCHECKED_TRANSITION for effect in specialized
    )
    if counter_subjects and has_transition:
        catalog_effects = [
            effect for entry in catalog for effect in entry.effects
            if effect.subject in counter_subjects
            or counter_subjects.intersection(effect.operands)
            or effect.kind == EffectKind.OBSERVABLE
        ]
        if not any(effect.kind == EffectKind.CONDITIONAL_RAISE for effect in catalog_effects):
            raise EffectLoweringError("no generic conditional raise for counter transition")
        effects.extend(catalog_effects)

    instruction = session.analysis.instructions.get(rule.family)
    if instruction is None:
        raise EffectLoweringError("generic family instruction missing")
    for part in instruction.parts:
        if not isinstance(part, session.analyzer.Uop):
            continue
        text = " ".join(_token_texts(part))
        span = source_span("Python/bytecodes.c", text, part.body.open.line)
        lower = text.lower()
        if any(word in text for word in ("Lookup", "GetAttr", "LoadGlobal", "Vectorcall")):
            policy = "ordered"
            if "GLOBALS" in text and "BUILTINS" in text:
                policy = "first-then-second"
            effects.append(
                Effect(EffectKind.LOOKUP, EffectPhase.GENERIC,
                       _opaque("container", text), policy,
                       operands=(_opaque("key", "name"),), source=span)
            )
        if any(word in lower for word in ("getattr", "descr", "super", "method")):
            effects.append(
                Effect(EffectKind.DESCRIPTOR_ROUTE, EffectPhase.GENERIC,
                       _opaque("type", text), "language-protocol",
                       operands=(_opaque("key", "name"),), source=span)
            )
        outputs = tuple(item.name for item in part.stack.outputs)
        if outputs and effects:
            relation = "method-pair" if "self_or_null" in text else "value"
            effects.append(
                Effect(EffectKind.OBSERVABLE, EffectPhase.GENERIC,
                       _opaque("observation", relation), relation,
                       operands=tuple(_opaque("output", item) for item in outputs),
                       source=span)
            )
    if not effects:
        raise EffectLoweringError("generic path has no source-derived effect")
    return identified_effects(effects)


def _load_construction_index(
    generated_dir: Path, commit: str
) -> tuple[dict[str, list[tuple[dict[str, Any], dict[str, Any], Path]]], list[Path]]:
    result: dict[str, list[tuple[dict[str, Any], dict[str, Any], Path]]] = defaultdict(list)
    consumed: list[Path] = []
    for path in sorted(generated_dir.glob("CPython315*Construction.json")):
        try:
            report = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if report.get("commit") != commit:
            continue
        for entry in report.get("constructions", []):
            target = entry.get("target_opcode")
            if isinstance(target, str):
                result[target].append((entry, report, path))
                consumed.append(path)
        # LOAD_GLOBAL uses top-level, target-tagged rows.
        if isinstance(report.get("generic_load"), dict):
            for path_row in report.get("installation_paths", []):
                target = path_row.get("target")
                if not isinstance(target, str):
                    continue
                pseudo = {
                    "target_opcode": target,
                    "construction_source_line": path_row.get("source_line"),
                    "cache_writes": [row for row in report.get("cache_writes", []) if row.get("target") == target],
                    "cache_bindings": [row for row in report.get("cache_bindings", []) if row.get("target") == target],
                    "execution_cache_reads": [row for row in report.get("cache_bindings", []) if row.get("target") == target],
                    "execution_guards": path_row.get("required_checks", []),
                    "source_bindings": [],
                    "assertions": [],
                    "excluded_exit_classes": [],
                }
                result[target].append((pseudo, report, path))
                consumed.append(path)
        # LOAD_SUPER has no inline cache but does have installer/compiler
        # branch provenance and an extended method observation contract.
        if isinstance(report.get("generic_step"), dict):
            for path_row in report.get("installation_paths", []):
                target = path_row.get("target")
                if not isinstance(target, str):
                    continue
                fast_key = "method_fast_step" if report.get("method_fast_step", {}).get("target") == target else "attr_fast_step"
                pseudo = {
                    "target_opcode": target,
                    "construction_source_line": path_row.get("source_line"),
                    "cache_writes": [],
                    "cache_bindings": [],
                    "execution_cache_reads": [],
                    "execution_guards": [item.get("condition", "") for item in path_row.get("branch_facts", [])],
                    "source_bindings": [],
                    "assertions": [],
                    "excluded_exit_classes": [],
                    "descriptor_case": fast_key,
                }
                result[target].append((pseudo, report, path))
                consumed.append(path)
    return dict(result), sorted(set(consumed))


def _construction_effects(
    root: Path,
    entries: list[tuple[dict[str, Any], dict[str, Any], Path]],
) -> tuple[tuple[Effect, ...], tuple[Effect, ...], tuple[ProvenanceEdge, ...], tuple[AssumptionLedgerEntry, ...], tuple[str, ...]]:
    installer: list[Effect] = []
    preconditions: list[Effect] = []
    edges: list[ProvenanceEdge] = []
    ledger: list[AssumptionLedgerEntry] = []
    paths: set[str] = set()
    for entry, report, path in entries:
        paths.add(str(path))
        relative = str(report.get("construction_source_file") or report.get("installation_source_file") or "Python/specialize.c")
        default_line = int(entry.get("construction_source_line") or 1)
        for row in entry.get("cache_writes", []):
            line = int(row.get("source_line") or default_line)
            span = _span(root, relative, line)
            field = str(row.get("field") or row.get("name") or "unknown")
            subject = _opaque("cache-field", field)
            value = str(row.get("value") or row.get("written_value") or "source-value")
            installer.append(
                Effect(EffectKind.CACHE_WRITE, EffectPhase.INSTALLER, subject,
                       "write", _opaque("value", value), source=span)
            )
        for row in entry.get("cache_bindings", []):
            field = str(row.get("layout_field") or row.get("field") or row.get("reader_name") or "unknown")
            line = int(row.get("writer_line") or default_line)
            span = _span(root, relative, line)
            producer = _opaque("installer-write", field)
            consumer = _opaque("cache-field", field)
            edges.append(ProvenanceEdge(producer, consumer, "write-to-read", span))
            ledger.append(
                AssumptionLedgerEntry(
                    assumption_id=_opaque("assumption", f"binding:{field}"),
                    classification=AssumptionClass.DERIVED,
                    statement="installer write is byte-layout-bound to runtime cache read",
                    consumed_by=(consumer,), source=span,
                ).with_identity()
            )
        for assertion in entry.get("assertions", []):
            span = _span(root, relative, default_line)
            preconditions.append(
                Effect(EffectKind.GUARD_PREDICATE, EffectPhase.PRECONDITION,
                       _opaque("source-precondition", str(assertion)),
                       "predicate-holds", True, source=span)
            )
        if entry.get("descriptor_case"):
            span = _span(root, relative, default_line)
            installer.append(
                Effect(EffectKind.DESCRIPTOR_ROUTE, EffectPhase.INSTALLER,
                       _opaque("classification", str(entry["descriptor_case"])),
                       "captured", source=span)
            )
        for exclusion in entry.get("excluded_exit_classes", []):
            ledger.append(
                AssumptionLedgerEntry(
                    assumption_id=_opaque("exclusion", str(exclusion)),
                    classification=AssumptionClass.EXCLUDED,
                    statement=f"profile-excluded execution class: {exclusion}",
                    consumed_by=("profile",),
                ).with_identity()
            )
        for statement in report.get("remaining_trusted_contracts", []):
            ledger.append(
                AssumptionLedgerEntry(
                    assumption_id=_opaque("trusted-contract", str(statement)),
                    classification=AssumptionClass.TRUSTED,
                    statement=str(statement),
                    consumed_by=("cache-relation",),
                ).with_identity()
            )
    # The current pilot is explicitly sequential/GIL.  It must not silently
    # promote FT_ATOMIC source syntax into a free-threaded proof.
    ledger.append(
        AssumptionLedgerEntry(
            assumption_id=_opaque("profile", "free-threaded-memory-ordering"),
            classification=AssumptionClass.EXCLUDED,
            statement="free-threaded memory ordering is outside the gil-sequential profile",
            consumed_by=("profile",),
        ).with_identity()
    )
    return (
        identified_effects(installer),
        identified_effects(preconditions),
        tuple(edges),
        tuple(dict.fromkeys(ledger)),
        tuple(sorted(paths)),
    )


def _invalidation_effects(root: Path, generated_dir: Path, commit: str) -> tuple[Effect, ...]:
    path = generated_dir / "CPython315VersionInvalidation.json"
    if not path.is_file():
        return ()
    report = json.loads(path.read_text())
    if report.get("commit") != commit:
        return ()
    info = report.get("type_invalidation", {})
    relative = str(info.get("source_file") or "Objects/typeobject.c")
    effects: list[Effect] = []
    for row in info.get("version_clear_calls", []):
        line = int(row["source_line"])
        effects.append(
            Effect(EffectKind.INVALIDATE, EffectPhase.MUTATION,
                   _opaque("owner", str(row.get("arguments", ["owner"])[0])),
                   "clear-version", 0, source=_span(root, relative, line))
        )
    for row in info.get("recursive_calls", []):
        line = int(row["source_line"])
        effects.append(
            Effect(EffectKind.INVALIDATE, EffectPhase.MUTATION,
                   _opaque("owner", "subclass"), "recursive",
                   source=_span(root, relative, line))
        )
    return identified_effects(effects)


def lower_specialization_effects(
    session: ExtractionSession,
    rule: SpecializationRule,
    *,
    generated_dir: Path,
    construction_index: Mapping[str, list[tuple[dict[str, Any], dict[str, Any], Path]]] | None = None,
    helper_catalog: tuple[HelperEffectCatalogEntry, ...] | None = None,
) -> SourceEffectSummary:
    catalog = helper_catalog or build_helper_effect_catalog(session.cpython_root)
    specialized, guards_and_deopts = _specialized_effects(session, rule)
    guards = tuple(
        effect for effect in guards_and_deopts
        if effect.kind == EffectKind.GUARD_PREDICATE
    )
    generic = _generic_instruction_effects(session, rule, specialized, catalog)
    if construction_index is None:
        construction_index, _ = _load_construction_index(generated_dir, session.commit)
    entries = list(construction_index.get(rule.name, ()))
    if entries:
        installer, preconditions, provenance, assumptions, paths = _construction_effects(
            session.cpython_root, entries
        )
        mutation = _invalidation_effects(
            session.cpython_root, generated_dir, session.commit
        )
    else:
        installer = preconditions = mutation = ()
        provenance = ()
        assumptions = ()
        paths = ()
    # Deopt effects remain in specialized transition evidence, while the
    # actual fast-path predicate is separately available in ``guards``.
    specialized_full = identified_effects(
        (*specialized, *(effect for effect in guards_and_deopts
                         if effect.kind == EffectKind.DEOPT))
    )
    semantic_payload = {
        "commit": session.commit,
        "generic": [asdict(item) for item in generic],
        "specialized": [asdict(item) for item in specialized_full],
        "guards": [asdict(item) for item in guards],
        "installer": [asdict(item) for item in installer],
        "mutation": [asdict(item) for item in mutation],
    }
    problem_id = digest(semantic_payload)
    problem = EffectProblem(
        problem_id=problem_id,
        source_commit=session.commit,
        preconditions=preconditions,
        guards=guards,
        generic=generic,
        specialized=specialized_full,
        installer=installer,
        mutation=mutation,
        provenance=provenance,
        assumptions=assumptions,
    )
    source_rule_hash = digest(
        {
            "commit": session.commit,
            "source": asdict(rule.source),
            "parts": [asdict(part) for part in rule.parts],
        }
    )
    return SourceEffectSummary(
        schema_version=EFFECT_IR_SCHEMA_VERSION,
        label=rule.name,
        source_version=session.cpython_version,
        source_commit=session.commit,
        source_rule_sha256=source_rule_hash,
        problem=problem,
        helper_catalog_hashes=tuple(entry.semantic_sha256 for entry in catalog),
        construction_inputs=paths,
    )


def construction_index(generated_dir: Path, commit: str) -> dict[str, list[tuple[dict[str, Any], dict[str, Any], Path]]]:
    return _load_construction_index(generated_dir, commit)[0]

