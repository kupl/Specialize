from __future__ import annotations

"""Guard-selected relational IR for ``BINARY_OP_EXTEND`` descriptors.

The descriptor table is one specialization rule, but each installed cache
entry selects one row.  A useful proof therefore need not assign a Python
meaning to every action helper.  It only has to establish, for the selected
row, that the generic dispatch route reaches the same observable C action.

This module extracts that row-local relation from CPython source.  It is
deliberately partial and fail-closed: rows whose generic route has not yet
been reduced to a checked C relation remain explicit unresolved frontiers.
"""

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any, Mapping

from .binary_extend_construction import (
    BinaryExtendConstructionReport,
    DescriptorRow,
    build_binary_extend_construction_report,
    descriptor_table_sha256,
)
from .extractor import analyze_cpython_source_file
from .source_effect_ir import (
    SourceEffect,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


BINARY_EXTEND_RELATIONAL_IR_SCHEMA_VERSION = 3

_SOURCE_FILES = (
    "Include/pytypedefs.h",
    "Include/object.h",
    "Include/longobject.h",
    "Include/floatobject.h",
    "Include/cpython/object.h",
    "Include/cpython/floatobject.h",
    "Include/cpython/longintrepr.h",
    "Include/cpython/dictobject.h",
    "Include/dictobject.h",
    "Include/internal/pycore_abstract.h",
    "Include/internal/pycore_long.h",
    "Python/ceval.c",
    "Python/specialize.c",
    "Objects/abstract.c",
    "Objects/longobject.c",
    "Objects/floatobject.c",
    "Objects/listobject.c",
    "Objects/tupleobject.c",
    "Objects/bytesobject.c",
    "Objects/unicodeobject.c",
    "Objects/dictobject.c",
)

_ACTION_MACRO_CATEGORIES = {
    "BITWISE_LONGS_ACTION": "compact-bitwise",
    "FLOAT_LONG_ACTION": "mixed-float-arithmetic",
    "LONG_FLOAT_ACTION": "mixed-float-arithmetic",
    "SEQ_INT_MULTIPLY_ACTION": "integer-count-repeat",
}


class BinaryExtendRelationalIRError(RuntimeError):
    pass


def _configure_target_pyconfig(
    root: Path,
) -> tuple[tempfile.TemporaryDirectory[str], Path]:
    """Generate a target ABI header without mutating the CPython checkout."""

    configure = root / "configure"
    if not configure.is_file():
        raise BinaryExtendRelationalIRError(
            "unconfigured CPython checkout has no configure script"
        )
    temporary = tempfile.TemporaryDirectory(
        prefix="cris-cpython-pyconfig-"
    )
    completed = subprocess.run(
        [
            str(configure),
            "--without-ensurepip",
            "--disable-test-modules",
        ],
        cwd=temporary.name,
        check=False,
        capture_output=True,
        text=True,
        timeout=180,
    )
    generated = Path(temporary.name) / "pyconfig.h"
    if completed.returncode != 0 or not generated.is_file():
        diagnostic = (completed.stderr or completed.stdout).strip()
        temporary.cleanup()
        raise BinaryExtendRelationalIRError(
            "cannot derive CPython target ABI configuration"
            + (f": {diagnostic[-800:]}" if diagnostic else "")
        )
    return temporary, generated


def _digest(value: Any) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            default=lambda item: asdict(item),
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class BinaryExtendSourceTextBinding:
    """Content receipt for syntax not materialized as a C function region."""

    role: str
    source_file: str
    start_line: int
    end_line: int
    content_sha256: str


@dataclass(frozen=True)
class _ProviderMacroSpec:
    provider: str
    dispatch_kind: str
    number_slots: tuple[str, ...]
    source_bindings: tuple[BinaryExtendSourceTextBinding, ...]


@dataclass(frozen=True)
class _RepeatActionSpec:
    action: str
    repeat_leaf: str
    sequence_operand: str
    count_operand: str
    source_bindings: tuple[BinaryExtendSourceTextBinding, ...]


@dataclass(frozen=True)
class _ArithmeticActionSpec:
    action: str
    category: str
    operation: str
    operator: str
    lhs_kind: str
    rhs_kind: str
    boxer: str
    float_accessor: str | None
    source_bindings: tuple[BinaryExtendSourceTextBinding, ...]


def _row_sha256(row: DescriptorRow) -> str:
    return _digest(row.semantic_tuple())


def _strip_address(value: str) -> str:
    return value.removeprefix("&").strip()


def _unique_region(
    index: SourceEffectIndex,
    name: str,
    *,
    kinds: tuple[str, ...] = (),
) -> SourceEffectRegion:
    matches = tuple(
        region
        for region in index.regions
        if region.provenance_name == name
        and (not kinds or region.region_kind in kinds)
    )
    if len(matches) != 1:
        raise BinaryExtendRelationalIRError(
            f"expected one source region for {name}, got {len(matches)}"
        )
    return matches[0]


def _binding(
    region: SourceEffectRegion,
    field: str,
) -> SourceEffect | None:
    matches = tuple(
        effect
        for effect in region.effects
        if effect.kind == "bind" and effect.subject == field
    )
    if len(matches) > 1:
        raise BinaryExtendRelationalIRError(
            f"ambiguous {field} binding in {region.provenance_name}"
        )
    return matches[0] if matches else None


def _required_binding(
    region: SourceEffectRegion,
    field: str,
) -> SourceEffect:
    effect = _binding(region, field)
    if effect is None:
        raise BinaryExtendRelationalIRError(
            f"missing {field} binding in {region.provenance_name}"
        )
    return effect


def _slot_argument(argument: str) -> str | None:
    match = re.fullmatch(
        r"NB_SLOT\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        argument,
    )
    return match.group(1) if match else None


def _provider_slots(
    provider: SourceEffectRegion,
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[SourceEffect, ...]]:
    """Extract ordered number and sequence slots from one provider body."""

    dispatches = tuple(
        effect
        for effect in provider.effects
        if effect.kind == "call" and effect.subject in {"BINARY_OP1", "BINARY_IOP1"}
    )
    if len(dispatches) != 1:
        raise BinaryExtendRelationalIRError(
            f"{provider.provenance_name} lacks one binary slot dispatch"
        )
    dispatch = dispatches[0]
    slot_arguments = (
        dispatch.arguments[2:3]
        if dispatch.subject == "BINARY_OP1"
        else dispatch.arguments[2:4]
    )
    number_slots = tuple(_slot_argument(argument) for argument in slot_arguments)
    if not number_slots or any(slot is None for slot in number_slots):
        raise BinaryExtendRelationalIRError(
            f"{provider.provenance_name} has an unresolved number slot"
        )

    sequence_slots: list[str] = []
    selected_effects: list[SourceEffect] = [dispatch]
    for effect in provider.effects:
        if effect.kind != "read":
            continue
        match = re.search(
            r"->\s*(sq_(?:inplace_)?(?:concat|repeat))\b",
            effect.subject,
        )
        if match is None:
            continue
        slot = match.group(1)
        if slot not in sequence_slots:
            sequence_slots.append(slot)
        selected_effects.append(effect)
    if not sequence_slots:
        raise BinaryExtendRelationalIRError(
            f"{provider.provenance_name} has no sequence fallback"
        )

    selected_effects.extend(
        effect
        for effect in provider.effects
        if effect.kind == "call"
        and effect.subject
        in {"m -> sq_concat", "func", "sequence_repeat"}
    )
    return (
        tuple(slot for slot in number_slots if slot is not None),
        tuple(sequence_slots),
        tuple(dict.fromkeys(selected_effects)),
    )


def _action_macro_categories(source: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for macro, category in _ACTION_MACRO_CATEGORIES.items():
        pattern = re.compile(
            rf"^\s*{re.escape(macro)}\s*\(\s*"
            r"([A-Za-z_][A-Za-z0-9_]*)\s*,",
            re.MULTILINE,
        )
        for match in pattern.finditer(source):
            action = match.group(1)
            previous = result.get(action)
            if previous is not None and previous != category:
                raise BinaryExtendRelationalIRError(
                    f"action {action} has conflicting macro categories"
                )
            result[action] = category
    return result


def _row_category(
    row: DescriptorRow,
    action_categories: Mapping[str, str],
) -> str:
    macro_category = action_categories.get(row.action)
    if macro_category is not None:
        return macro_category
    if row.guard == "NULL":
        if row.lhs_type == row.rhs_type and row.lhs_type != "NULL":
            return "exact-type-shared-leaf"
        return "exact-type-mixed-action"
    return "guarded-action"


def _source_text_binding(
    *,
    role: str,
    source_file: str,
    lines: list[str],
    start_line: int,
    end_line: int,
) -> BinaryExtendSourceTextBinding:
    if start_line < 1 or end_line < start_line or end_line > len(lines):
        raise BinaryExtendRelationalIRError(
            f"invalid {role} source span {start_line}-{end_line}"
        )
    content = "\n".join(lines[start_line - 1:end_line]) + "\n"
    return BinaryExtendSourceTextBinding(
        role=role,
        source_file=source_file,
        start_line=start_line,
        end_line=end_line,
        content_sha256=sha256(content.encode(errors="surrogateescape")).hexdigest(),
    )


def _macro_definition_binding(
    *,
    source: str,
    source_file: str,
    macro: str,
) -> tuple[BinaryExtendSourceTextBinding, str]:
    lines = source.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines, start=1)
            if re.match(
                rf"^\s*#\s*define\s+{re.escape(macro)}(?:\s|\()",
                line,
            )
        ),
        None,
    )
    if start is None:
        raise BinaryExtendRelationalIRError(
            f"source macro {macro} is missing from {source_file}"
        )
    end = start
    while end < len(lines) and lines[end - 1].rstrip().endswith("\\"):
        end += 1
    binding = _source_text_binding(
        role=f"source-macro:{macro}",
        source_file=source_file,
        lines=lines,
        start_line=start,
        end_line=end,
    )
    return binding, "\n".join(lines[start - 1:end])


def _all_macro_definition_bindings(
    *,
    source: str,
    source_file: str,
    macro: str,
) -> tuple[BinaryExtendSourceTextBinding, ...]:
    """Bind every conditional definition of one source macro."""

    lines = source.splitlines()
    starts = tuple(
        index
        for index, line in enumerate(lines, start=1)
        if re.match(
            rf"^\s*#\s*define\s+{re.escape(macro)}(?:\s|\()",
            line,
        )
    )
    if not starts:
        raise BinaryExtendRelationalIRError(
            f"source macro {macro} is missing from {source_file}"
        )
    result: list[BinaryExtendSourceTextBinding] = []
    for ordinal, start in enumerate(starts):
        end = start
        while end < len(lines) and lines[end - 1].rstrip().endswith("\\"):
            end += 1
        result.append(_source_text_binding(
            role=f"source-macro:{macro}:{ordinal}",
            source_file=source_file,
            lines=lines,
            start_line=start,
            end_line=end,
        ))
    return tuple(result)


def _provider_macro_specs(source: str) -> dict[str, _ProviderMacroSpec]:
    """Extract the generic-provider wrappers generated by two source macros."""

    lines = source.splitlines()
    definitions: dict[str, BinaryExtendSourceTextBinding] = {}
    for macro in ("BINARY_FUNC", "INPLACE_BINOP"):
        start = next(
            (
                index
                for index, line in enumerate(lines, start=1)
                if re.match(rf"^\s*#\s*define\s+{macro}\s*\(", line)
            ),
            None,
        )
        if start is None:
            raise BinaryExtendRelationalIRError(
                f"generic provider macro {macro} is missing"
            )
        end = start
        while end < len(lines) and lines[end - 1].rstrip().endswith("\\"):
            end += 1
        definitions[macro] = _source_text_binding(
            role=f"generic-provider-macro:{macro}",
            source_file="Objects/abstract.c",
            lines=lines,
            start_line=start,
            end_line=end,
        )

    patterns = (
        (
            "BINARY_FUNC",
            "BINARY_OP1",
            re.compile(
                r"^\s*BINARY_FUNC\s*\(\s*"
                r"(?P<provider>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
                r"(?P<slot>[A-Za-z_][A-Za-z0-9_]*)\s*,",
            ),
        ),
        (
            "INPLACE_BINOP",
            "BINARY_IOP1",
            re.compile(
                r"^\s*INPLACE_BINOP\s*\(\s*"
                r"(?P<provider>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
                r"(?P<iop>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
                r"(?P<slot>[A-Za-z_][A-Za-z0-9_]*)\s*,",
            ),
        ),
    )
    result: dict[str, _ProviderMacroSpec] = {}
    for line_number, line in enumerate(lines, start=1):
        for macro, dispatch_kind, pattern in patterns:
            match = pattern.match(line)
            if match is None:
                continue
            provider = match.group("provider")
            slots = (
                (match.group("slot"),)
                if dispatch_kind == "BINARY_OP1"
                else (match.group("iop"), match.group("slot"))
            )
            invocation = _source_text_binding(
                role=f"generic-provider-instantiation:{provider}",
                source_file="Objects/abstract.c",
                lines=lines,
                start_line=line_number,
                end_line=line_number,
            )
            if provider in result:
                raise BinaryExtendRelationalIRError(
                    f"duplicate generic provider macro for {provider}"
                )
            result[provider] = _ProviderMacroSpec(
                provider=provider,
                dispatch_kind=dispatch_kind,
                number_slots=slots,
                source_bindings=(definitions[macro], invocation),
            )
    return result


def _repeat_action_specs(source: str) -> dict[str, _RepeatActionSpec]:
    lines = source.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines, start=1)
            if re.match(
                r"^\s*#\s*define\s+SEQ_INT_MULTIPLY_ACTION\s*\(",
                line,
            )
        ),
        None,
    )
    if start is None:
        # Older descriptor tables contain no sequence/count rows.  Absence is
        # therefore a source-derived empty capability, not an unresolved
        # helper boundary; any live row naming such an action will still fail
        # closed below because it has no extracted action specification.
        return {}
    end = start
    while end < len(lines) and lines[end - 1].rstrip().endswith("\\"):
        end += 1
    definition = _source_text_binding(
        role="fast-action-macro:SEQ_INT_MULTIPLY_ACTION",
        source_file="Python/specialize.c",
        lines=lines,
        start_line=start,
        end_line=end,
    )
    compact_definition = re.sub(
        r"\s+", "", "\n".join(lines[start - 1:end])
    )
    if not all(
        fragment in compact_definition
        for fragment in (
            "PyLong_AsSsize_t(COUNT)",
            "if(count==-1&&PyErr_Occurred())",
            "returnNULL;",
            "returnREPEAT(SEQ,count);",
        )
    ):
        raise BinaryExtendRelationalIRError(
            "sequence/integer multiply action macro changed"
        )
    pattern = re.compile(
        r"^\s*SEQ_INT_MULTIPLY_ACTION\s*\(\s*"
        r"(?P<action>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<leaf>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
        r"(?P<sequence>lhs|rhs)\s*,\s*(?P<count>lhs|rhs)\s*\)"
    )
    result: dict[str, _RepeatActionSpec] = {}
    for line_number, line in enumerate(lines, start=1):
        match = pattern.match(line)
        if match is None:
            continue
        if match.group("sequence") == match.group("count"):
            raise BinaryExtendRelationalIRError(
                "repeat action aliases its sequence and count operands"
            )
        action = match.group("action")
        invocation = _source_text_binding(
            role=f"fast-action-instantiation:{action}",
            source_file="Python/specialize.c",
            lines=lines,
            start_line=line_number,
            end_line=line_number,
        )
        result[action] = _RepeatActionSpec(
            action=action,
            repeat_leaf=match.group("leaf"),
            sequence_operand=match.group("sequence"),
            count_operand=match.group("count"),
            source_bindings=(definition, invocation),
        )
    return result


_OPERATION_BY_ARITHMETIC_OPERATOR = {
    "+": "add",
    "-": "subtract",
    "*": "multiply",
    "/": "true-divide",
    "&": "bitwise-and",
    "^": "bitwise-xor",
    "|": "bitwise-or",
}


def _contains_in_order(text: str, fragments: tuple[str, ...]) -> bool:
    cursor = 0
    for fragment in fragments:
        found = text.find(fragment, cursor)
        if found < 0:
            return False
        cursor = found + len(fragment)
    return True


def _arithmetic_action_specs(source: str) -> dict[str, _ArithmeticActionSpec]:
    """Recover macro-generated arithmetic actions without naming members.

    The grammar recognizes the three source macro forms.  Concrete action
    names and operators come only from their live invocations, so a new
    member using the same source form is handled without extending a
    whitelist.
    """

    lines = source.splitlines()
    macro_profiles = {
        "BITWISE_LONGS_ACTION": (
            "compact-bitwise",
            "exact-compact-long",
            "exact-compact-long",
            "PyLong_FromSsize_t",
            (
                "Py_ssize_trhs_val=_PyLong_CompactValue((PyLongObject*)rhs);",
                "Py_ssize_tlhs_val=_PyLong_CompactValue((PyLongObject*)lhs);",
                "returnPyLong_FromSsize_t(lhs_valOPrhs_val);",
            ),
        ),
        "FLOAT_LONG_ACTION": (
            "mixed-float-arithmetic",
            "exact-float",
            "exact-compact-long",
            "PyFloat_FromDouble",
            (
                "Py_ssize_trhs_val=_PyLong_CompactValue((PyLongObject*)rhs);",
                "returnPyFloat_FromDouble(lhs_valOPrhs_val);",
            ),
        ),
        "LONG_FLOAT_ACTION": (
            "mixed-float-arithmetic",
            "exact-compact-long",
            "exact-float",
            "PyFloat_FromDouble",
            (
                "Py_ssize_tlhs_val=_PyLong_CompactValue((PyLongObject*)lhs);",
                "returnPyFloat_FromDouble(lhs_valOPrhs_val);",
            ),
        ),
    }
    result: dict[str, _ArithmeticActionSpec] = {}
    for macro, (
        category,
        lhs_kind,
        rhs_kind,
        boxer,
        required_fragments,
    ) in macro_profiles.items():
        definition, definition_source = _macro_definition_binding(
            source=source,
            source_file="Python/specialize.c",
            macro=macro,
        )
        normalized = re.sub(r"\s+", "", definition_source).replace("\\", "")
        if not _contains_in_order(normalized, required_fragments):
            raise BinaryExtendRelationalIRError(
                f"arithmetic action macro {macro} changed"
            )
        float_accessor: str | None = None
        if category == "mixed-float-arithmetic":
            float_operand = "lhs" if lhs_kind == "exact-float" else "rhs"
            float_local = "lhs_val" if lhs_kind == "exact-float" else "rhs_val"
            accessor_match = re.search(
                rf"double{float_local}="
                r"(?P<accessor>PyFloat_(?:AS_DOUBLE|AsDouble))"
                rf"\({float_operand}\);",
                normalized,
            )
            if accessor_match is None:
                raise BinaryExtendRelationalIRError(
                    f"arithmetic action macro {macro} lost its float payload"
                )
            float_accessor = accessor_match.group("accessor")
        invocation_pattern = re.compile(
            rf"^\s*{re.escape(macro)}\s*\(\s*"
            r"(?P<action>[A-Za-z_][A-Za-z0-9_]*)\s*,\s*"
            r"(?P<operator>[+*/&^|\-])\s*\)\s*$"
        )
        for line_number, line in enumerate(lines, start=1):
            match = invocation_pattern.match(line)
            if match is None:
                continue
            action = match.group("action")
            operator = match.group("operator")
            if action in result:
                raise BinaryExtendRelationalIRError(
                    f"duplicate arithmetic action {action}"
                )
            invocation = _source_text_binding(
                role=f"fast-action-instantiation:{action}",
                source_file="Python/specialize.c",
                lines=lines,
                start_line=line_number,
                end_line=line_number,
            )
            result[action] = _ArithmeticActionSpec(
                action=action,
                category=category,
                operation=_OPERATION_BY_ARITHMETIC_OPERATOR[operator],
                operator=operator,
                lhs_kind=lhs_kind,
                rhs_kind=rhs_kind,
                boxer=boxer,
                float_accessor=float_accessor,
                source_bindings=(definition, invocation),
            )
    return result


def _region_source_text(
    root: Path,
    region: SourceEffectRegion,
    overrides: Mapping[str, Path],
) -> str:
    path = overrides.get(region.span.source_file, root / region.span.source_file)
    lines = path.read_text(errors="surrogateescape").splitlines()
    return "\n".join(
        lines[region.span.start_line - 1:region.span.end_line]
    )


def _never_returns_notimplemented(
    root: Path,
    region: SourceEffectRegion,
    overrides: Mapping[str, Path],
) -> bool:
    """Recognize the strict NULL-or-NewRef result shape used by dict ior."""

    source = _region_source_text(root, region, overrides)
    if "Py_RETURN_NOTIMPLEMENTED" in source or "Py_NotImplemented" in source:
        return False
    returns = tuple(
        effect.subject.strip()
        for effect in region.effects
        if effect.kind == "return"
    )
    return bool(returns) and all(
        value == "NULL"
        or re.fullmatch(
            r"Py_NewRef\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s*\)",
            value,
        )
        for value in returns
    )


def _prove_exact_type_implies_predicate(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
    exact_type: SourceEffectRegion,
    predicate: str,
) -> tuple[tuple[BinaryExtendSourceTextBinding, ...], str]:
    """Derive an exact-type predicate from live header macro definitions.

    This is a small recursive macro proof, not a predicate-name catalog.  It
    accepts either a direct ``Py_IS_TYPE`` test or a fast-subclass flag test;
    disjunction macros are handled by recursively finding one entailed arm.
    """

    header_files = (
        "Include/object.h",
        "Include/cpython/object.h",
        "Include/longobject.h",
        "Include/floatobject.h",
        "Include/dictobject.h",
        "Include/cpython/dictobject.h",
    )
    sources = {
        source_file: overrides.get(source_file, root / source_file).read_text(
            errors="surrogateescape"
        )
        for source_file in header_files
        if overrides.get(source_file, root / source_file).is_file()
    }
    exact_type_name = exact_type.provenance_name
    flags = _required_binding(exact_type, "tp_flags")
    flag_text = " ".join(flags.arguments)

    def macro(name: str) -> tuple[BinaryExtendSourceTextBinding, str] | None:
        found: list[tuple[BinaryExtendSourceTextBinding, str]] = []
        for source_file, source in sources.items():
            try:
                found.append(_macro_definition_binding(
                    source=source,
                    source_file=source_file,
                    macro=name,
                ))
            except BinaryExtendRelationalIRError:
                continue
        if len(found) > 1:
            raise BinaryExtendRelationalIRError(
                f"predicate macro {name} is ambiguous"
            )
        return found[0] if found else None

    def visit(
        name: str,
        seen: frozenset[str],
    ) -> tuple[tuple[BinaryExtendSourceTextBinding, ...], str] | None:
        if name in seen:
            return None
        definition = macro(name)
        if definition is None:
            return None
        binding, source = definition
        normalized = re.sub(r"\s+", "", source).replace("\\", "")
        direct_types = tuple(re.findall(
            r"Py_IS_TYPE\([^,]+,&([A-Za-z_][A-Za-z0-9_]*)\)",
            normalized,
        ))
        if exact_type_name in direct_types:
            return (binding,), f"exact-type:{exact_type_name}"
        type_check_calls = tuple(re.findall(
            r"([A-Za-z_][A-Za-z0-9_]*)\([^,()]+,&"
            + re.escape(exact_type_name)
            + r"\)",
            normalized,
        ))
        for type_check_name in type_check_calls:
            implementations = tuple(
                region
                for region in index.regions
                if region.provenance_name == type_check_name
                and region.region_kind == "function"
            )
            if len(implementations) != 1:
                continue
            implementation = implementations[0]
            implementation_source = _normalized_region_source(
                root, implementation, overrides
            )
            if not re.search(
                r"returnPy_IS_TYPE\([^,]+,[^)]+\)\|\|",
                implementation_source,
            ):
                continue
            implementation_path = overrides.get(
                implementation.span.source_file,
                root / implementation.span.source_file,
            )
            implementation_lines = implementation_path.read_text(
                errors="surrogateescape"
            ).splitlines()
            implementation_binding = _source_text_binding(
                role=f"exact-type-first-disjunct:{type_check_name}",
                source_file=implementation.span.source_file,
                lines=implementation_lines,
                start_line=implementation.span.start_line,
                end_line=implementation.span.end_line,
            )
            return (
                (binding, implementation_binding),
                f"exact-type-first-disjunct:{type_check_name}",
            )
        flag_matches = tuple(re.findall(
            r"PyType_FastSubclass\(Py_TYPE\([^)]*\),"
            r"([A-Za-z_][A-Za-z0-9_]*)\)",
            normalized,
        ))
        for flag in flag_matches:
            if flag in flag_text:
                fast_subclass = macro("PyType_FastSubclass")
                bindings = (binding,)
                if fast_subclass is not None:
                    bindings += (fast_subclass[0],)
                return bindings, f"exact-type-flag:{flag}"
        candidates = tuple(dict.fromkeys(re.findall(
            r"\b([A-Za-z_][A-Za-z0-9_]*(?:Check|CheckExact))\s*\(",
            source,
        )))
        for candidate in candidates:
            if candidate == name:
                continue
            proof = visit(candidate, seen | {name})
            if proof is not None:
                bindings, reason = proof
                return (binding, *bindings), f"macro-disjunction:{reason}"
        return None

    proof = visit(predicate, frozenset())
    if proof is None:
        raise BinaryExtendRelationalIRError(
            f"exact type {exact_type_name} does not source-entail {predicate}"
        )
    bindings, reason = proof
    return tuple(dict.fromkeys(bindings)), reason


@dataclass(frozen=True)
class BinaryExtendRowRelation:
    row_index: int
    row_sha256: str
    source_line: int
    oparg: str
    category: str
    guard: str
    action: str
    lhs_type: str
    rhs_type: str
    generic_provider: str
    number_slots: tuple[str, ...]
    sequence_slots: tuple[str, ...]
    selected_generic_leaf: str | None
    selected_leaf_arguments: tuple[str, ...]
    relation_kind: str
    status: str
    diagnostic: str | None
    source_binding: SourceEvidenceBinding | None
    source_text_bindings: tuple[BinaryExtendSourceTextBinding, ...]
    semantic_operation: str | None = None
    c_operator: str | None = None
    guard_operand_kinds: tuple[str, ...] = ()
    result_boxer: str | None = None
    observable_projection: str | None = None
    normalization_obligations: tuple[str, ...] = ()

    def semantic_payload(self) -> dict[str, Any]:
        return {
            "row_sha256": self.row_sha256,
            "oparg": self.oparg,
            "category": self.category,
            "guard": self.guard,
            "action": self.action,
            "lhs_type": self.lhs_type,
            "rhs_type": self.rhs_type,
            "generic_provider": self.generic_provider,
            "number_slots": self.number_slots,
            "sequence_slots": self.sequence_slots,
            "selected_generic_leaf": self.selected_generic_leaf,
            "selected_leaf_arguments": self.selected_leaf_arguments,
            "relation_kind": self.relation_kind,
            "status": self.status,
            "source_effect_semantic_hash": (
                self.source_binding.source_effect_semantic_hash
                if self.source_binding is not None
                else None
            ),
            "interprocedural_binding_hash": (
                self.source_binding.interprocedural_binding_hash
                if self.source_binding is not None
                else None
            ),
            "source_text_bindings": self.source_text_bindings,
            "semantic_operation": self.semantic_operation,
            "c_operator": self.c_operator,
            "guard_operand_kinds": self.guard_operand_kinds,
            "result_boxer": self.result_boxer,
            "observable_projection": self.observable_projection,
            "normalization_obligations": self.normalization_obligations,
        }

    @property
    def semantic_sha256(self) -> str:
        return _digest(self.semantic_payload())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self) | {"semantic_sha256": self.semantic_sha256}


@dataclass(frozen=True)
class BinaryExtendRelationalIR:
    schema_version: int
    cpython_version: str
    commit: str
    descriptor_table_sha256: str
    row_count: int
    rows: tuple[BinaryExtendRowRelation, ...]
    classification_counts: tuple[tuple[str, int], ...]
    ready_relation_count: int
    unresolved_relation_count: int
    semantic_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def validate(self) -> None:
        if (
            self.schema_version != BINARY_EXTEND_RELATIONAL_IR_SCHEMA_VERSION
            or self.row_count != len(self.rows)
            or tuple(row.row_index for row in self.rows)
            != tuple(range(self.row_count))
            or self.ready_relation_count
            != sum(row.status == "source-derived-ready" for row in self.rows)
            or self.unresolved_relation_count
            != self.row_count - self.ready_relation_count
            or dict(self.classification_counts)
            != {
                category: sum(row.category == category for row in self.rows)
                for category in sorted({row.category for row in self.rows})
            }
        ):
            raise BinaryExtendRelationalIRError(
                "binary-extend relational IR aggregate is inconsistent"
            )
        expected = _digest({
            "schema_version": self.schema_version,
            "cpython_version": self.cpython_version,
            "commit": self.commit,
            "descriptor_table_sha256": self.descriptor_table_sha256,
            "rows": tuple(row.semantic_sha256 for row in self.rows),
            "classification_counts": self.classification_counts,
        })
        if self.semantic_sha256 != expected:
            raise BinaryExtendRelationalIRError(
                "binary-extend relational IR semantic digest changed"
            )


def _normalized_region_source(
    root: Path,
    region: SourceEffectRegion,
    overrides: Mapping[str, Path],
) -> str:
    return re.sub(
        r"\s+", "", _region_source_text(root, region, overrides)
    )


def _exact_descriptor_installer_region(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
) -> SourceEffectRegion:
    installer = _unique_region(
        index, "binary_op_extended_specialization", kinds=("function",)
    )
    normalized = _normalized_region_source(root, installer, overrides)
    if not _contains_in_order(
        normalized,
        (
            "d->guard!=NULL",
            "d->guard(lhs,rhs)",
            "Py_TYPE(lhs)==d->lhs_type",
            "Py_TYPE(rhs)==d->rhs_type",
            "if(match)",
            "*descr=d;",
        ),
    ):
        raise BinaryExtendRelationalIRError(
            "exact-type descriptor installer condition changed"
        )
    return installer


def _compact_bitwise_relation(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
    row_index: int,
    row: DescriptorRow,
    category: str,
    dispatch_table: SourceEffectRegion,
    provider_effect: SourceEffect,
    provider_spec: _ProviderMacroSpec | None,
    action_spec: _ArithmeticActionSpec,
    common_text_bindings: Mapping[
        str, tuple[BinaryExtendSourceTextBinding, ...]
    ],
) -> BinaryExtendRowRelation:
    """Normalize compact bitwise fast/generic C paths to one observation."""

    provider_name = provider_effect.value
    base = dict(
        row_index=row_index,
        row_sha256=_row_sha256(row),
        source_line=row.source_line,
        oparg=row.oparg,
        category=category,
        guard=row.guard,
        action=row.action,
        lhs_type=row.lhs_type,
        rhs_type=row.rhs_type,
        generic_provider=provider_name,
    )
    text_bindings: list[BinaryExtendSourceTextBinding] = list(
        action_spec.source_bindings
    )
    try:
        if (
            category != "compact-bitwise"
            or action_spec.category != category
            or action_spec.lhs_kind != "exact-compact-long"
            or action_spec.rhs_kind != "exact-compact-long"
            or action_spec.boxer != "PyLong_FromSsize_t"
            or row.guard != "compactlongs_guard"
        ):
            raise BinaryExtendRelationalIRError(
                "row is not a compact-long bitwise action"
            )

        compact_guard = _unique_region(
            index, "compactlongs_guard", kinds=("function",)
        )
        compact_operand = _unique_region(
            index, "is_compactlong", kinds=("function",)
        )
        if (
            "is_compactlong(lhs)&&is_compactlong(rhs)"
            not in _normalized_region_source(root, compact_guard, overrides)
            or not _contains_in_order(
                _normalized_region_source(root, compact_operand, overrides),
                (
                    "PyLong_CheckExact(v)",
                    "_PyLong_IsCompact((PyLongObject*)v)",
                ),
            )
        ):
            raise BinaryExtendRelationalIRError(
                "compact-long guard source shape changed"
            )

        if provider_spec is None:
            raise BinaryExtendRelationalIRError(
                "bitwise generic provider has no macro-derived slot route"
            )
        number_slots = provider_spec.number_slots
        if len(number_slots) not in {1, 2}:
            raise BinaryExtendRelationalIRError(
                "bitwise provider has an unresolved slot sequence"
            )
        text_bindings.extend(provider_spec.source_bindings)
        normal_slot = number_slots[-1]
        operation_by_slot = {
            "nb_and": "bitwise-and",
            "nb_xor": "bitwise-xor",
            "nb_or": "bitwise-or",
        }
        if operation_by_slot.get(normal_slot) != action_spec.operation:
            raise BinaryExtendRelationalIRError(
                "generic bitwise slot disagrees with the fast C operator"
            )

        long_type = _unique_region(
            index, "PyLong_Type", kinds=("initializer",)
        )
        number_table_effect = _required_binding(long_type, "tp_as_number")
        number_table = _unique_region(
            index, number_table_effect.value, kinds=("initializer",)
        )
        if len(number_slots) == 2 and _binding(
            number_table, number_slots[0]
        ) is not None:
            raise BinaryExtendRelationalIRError(
                "exact long gained a live in-place bitwise slot"
            )
        leaf_effect = _required_binding(number_table, normal_slot)
        generic_leaf = _unique_region(
            index, leaf_effect.value, kinds=("function",)
        )
        generic_source = _normalized_region_source(
            root, generic_leaf, overrides
        )
        generic_fragments = (
            "CHECK_BINOP(a,b);",
            "if(_PyLong_IsCompact(x)&&_PyLong_IsCompact(y))",
            "return(PyObject*)_PyLong_FromSTwoDigits("
            f"medium_value(x){action_spec.operator}medium_value(y));",
        )
        if not _contains_in_order(generic_source, generic_fragments):
            raise BinaryExtendRelationalIRError(
                "guard-selected generic compact bitwise branch changed"
            )

        fast_boxer = _unique_region(
            index, "PyLong_FromSsize_t", kinds=("function",)
        )
        generic_boxer = _unique_region(
            index, "_PyLong_FromSTwoDigits", kinds=("function",)
        )
        medium_boxer = _unique_region(
            index, "_PyLong_FromMedium", kinds=("function",)
        )
        large_boxer = _unique_region(
            index, "_PyLong_FromLarge", kinds=("function",)
        )
        medium_classifier = _unique_region(
            index, "is_medium_int", kinds=("function",)
        )
        small_provider = _unique_region(
            index, "get_small_int", kinds=("function",)
        )
        compact_value = _unique_region(
            index, "_PyLong_CompactValue", kinds=("function",)
        )
        compact_test = _unique_region(
            index, "_PyLong_IsCompact", kinds=("function",)
        )
        if (
            tuple(
                (effect.kind, effect.subject, effect.arguments)
                for effect in fast_boxer.effects
            )
            != (
                ("provides", "PyLong_FromSsize_t", ()),
                (
                    "call",
                    "PYLONG_FROM_INT",
                    ("size_t", "Py_ssize_t", "ival"),
                ),
            )
            or not _contains_in_order(
                _normalized_region_source(root, generic_boxer, overrides),
                (
                    "if(IS_SMALL_INT(x))",
                    "get_small_int((sdigit)x)",
                    "if(is_medium_int(x))",
                    "_PyLong_FromMedium((sdigit)x)",
                    "_PyLong_FromLarge(x)",
                ),
            )
            or not _contains_in_order(
                _normalized_region_source(root, medium_classifier, overrides),
                (
                    "twodigitsx_plus_mask=((twodigits)x)+PyLong_MASK;",
                    "returnx_plus_mask<((twodigits)PyLong_MASK)+PyLong_BASE;",
                ),
            )
        ):
            raise BinaryExtendRelationalIRError(
                "signed-word PyLong boxer normalization changed"
            )

        binary_op1 = _unique_region(index, "binary_op1", kinds=("function",))
        route_regions: list[SourceEffectRegion] = [binary_op1]
        if provider_spec.dispatch_kind == "BINARY_IOP1":
            route_regions.append(_unique_region(
                index, "binary_iop1", kinds=("function",)
            ))
        elif provider_spec.dispatch_kind != "BINARY_OP1":
            raise BinaryExtendRelationalIRError(
                "unsupported bitwise generic dispatch core"
            )

        semantic_regions = (
            compact_guard,
            compact_operand,
            long_type,
            number_table,
            generic_leaf,
            fast_boxer,
            generic_boxer,
            medium_boxer,
            large_boxer,
            medium_classifier,
            small_provider,
            compact_value,
            compact_test,
            *route_regions,
        )
        selected_effects: list[tuple[SourceEffectRegion, SourceEffect]] = [
            (dispatch_table, provider_effect),
            (long_type, number_table_effect),
            (number_table, leaf_effect),
        ]
        for region in semantic_regions:
            selected_effects.extend((region, effect) for effect in region.effects)
        for name in (
            "CHECK_BINOP",
            "PyLong_Check",
            "PyLong_CheckExact",
            "BINARY_OP1",
            "BINARY_IOP1",
            "PYLONG_FROM_INT",
            "IS_SMALL_INT",
            "_PY_IS_SMALL_INT",
            "medium_value",
            "signed-word-abi",
        ):
            text_bindings.extend(common_text_bindings[name])
        binding = index.bind_regions(
            "binary-extend-compact-bitwise-guard-selected-payload",
            tuple(dict.fromkeys((dispatch_table, *semantic_regions))),
            selected_effects=tuple(dict.fromkeys(selected_effects)),
            reject_unknown_calls=False,
        )
        return BinaryExtendRowRelation(
            **base,
            number_slots=number_slots,
            sequence_slots=(),
            selected_generic_leaf=generic_leaf.provenance_name,
            selected_leaf_arguments=("lhs", "rhs"),
            relation_kind=(
                "guard-selected-compact-bitwise-c-payload-equivalent-boxers"
            ),
            status="source-derived-ready",
            diagnostic=None,
            source_binding=binding,
            source_text_bindings=tuple(dict.fromkeys(text_bindings)),
            semantic_operation=action_spec.operation,
            c_operator=action_spec.operator,
            guard_operand_kinds=(
                "exact-compact-long", "exact-compact-long"
            ),
            result_boxer="_CRIS_PyLong_FromSignedWord_Observation",
            observable_projection=(
                "python-int-value+null-memory-error+control;"
                "fresh-allocation-identity-and-private-state-quotiented"
            ),
            normalization_obligations=(
                "guard-selects-two-exact-compact-longs",
                "generic-long-method-selects-compact-branch",
                "Py_ssize_t-and-stwodigits-are-signed-64-bit",
                "PyLong_FromSsize_t-and-_PyLong_FromSTwoDigits-share-"
                "small-medium-large-observation",
                "both-routes-box-identical-bitwise-C-payload",
            ),
        )
    except BinaryExtendRelationalIRError as error:
        return BinaryExtendRowRelation(
            **base,
            number_slots=(),
            sequence_slots=(),
            selected_generic_leaf=None,
            selected_leaf_arguments=(),
            relation_kind="unresolved-compact-bitwise-route",
            status="unresolved",
            diagnostic=str(error),
            source_binding=None,
            source_text_bindings=tuple(dict.fromkeys(text_bindings)),
            semantic_operation=action_spec.operation,
            c_operator=action_spec.operator,
            guard_operand_kinds=(
                "exact-compact-long", "exact-compact-long"
            ),
            result_boxer=None,
            observable_projection=None,
            normalization_obligations=(),
        )


def _mixed_float_relation(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
    row_index: int,
    row: DescriptorRow,
    category: str,
    dispatch_table: SourceEffectRegion,
    provider_effect: SourceEffect,
    provider_spec: _ProviderMacroSpec | None,
    action_spec: _ArithmeticActionSpec,
    common_text_bindings: Mapping[
        str, tuple[BinaryExtendSourceTextBinding, ...]
    ],
) -> BinaryExtendRowRelation:
    """Residualize one mixed float/compact-long generic dispatch route."""

    provider_name = provider_effect.value
    base = dict(
        row_index=row_index,
        row_sha256=_row_sha256(row),
        source_line=row.source_line,
        oparg=row.oparg,
        category=category,
        guard=row.guard,
        action=row.action,
        lhs_type=row.lhs_type,
        rhs_type=row.rhs_type,
        generic_provider=provider_name,
    )
    source_text_bindings: list[BinaryExtendSourceTextBinding] = list(
        action_spec.source_bindings
    )
    try:
        if (
            category != "mixed-float-arithmetic"
            or action_spec.category != category
            or action_spec.boxer != "PyFloat_FromDouble"
            or action_spec.float_accessor
            not in {"PyFloat_AS_DOUBLE", "PyFloat_AsDouble"}
            or {
                action_spec.lhs_kind,
                action_spec.rhs_kind,
            } != {"exact-float", "exact-compact-long"}
        ):
            raise BinaryExtendRelationalIRError(
                "row is not a mixed exact-float/compact-long action"
            )

        division = action_spec.operation == "true-divide"
        if action_spec.lhs_kind == "exact-float":
            base_guard = "float_compactlong_guard"
            expected_guard = (
                "nonzero_float_compactlong_guard" if division else base_guard
            )
        else:
            base_guard = "compactlong_float_guard"
            expected_guard = (
                "nonzero_compactlong_float_guard" if division else base_guard
            )
        if row.guard != expected_guard:
            raise BinaryExtendRelationalIRError(
                "descriptor guard disagrees with the action operand kinds"
            )

        guard = _unique_region(index, row.guard, kinds=("function",))
        guard_regions: list[SourceEffectRegion] = [guard]
        guard_selected: list[tuple[SourceEffectRegion, SourceEffect]] = [
            (guard, effect) for effect in guard.effects
        ]
        if division:
            base_guard_region = _unique_region(
                index, base_guard, kinds=("function",)
            )
            guard_regions.append(base_guard_region)
            guard_selected.extend(
                (base_guard_region, effect)
                for effect in base_guard_region.effects
            )
        else:
            base_guard_region = guard

        normalized_base_guard = _normalized_region_source(
            root, base_guard_region, overrides
        )
        float_accessor = action_spec.float_accessor
        assert float_accessor is not None
        if action_spec.lhs_kind == "exact-float":
            base_fragments = (
                "PyFloat_CheckExact(lhs)",
                f"!isnan({float_accessor}(lhs))",
                "PyLong_CheckExact(rhs)",
                "_PyLong_IsCompact((PyLongObject*)rhs)",
            )
            division_fragments = (
                "float_compactlong_guard(lhs,rhs)"
                "&&!_PyLong_IsZero((PyLongObject*)rhs)",
                "float_compactlong_guard(lhs,rhs)"
                "&&!PyLong_IsZero(rhs)",
            )
        else:
            base_fragments = (
                "PyLong_CheckExact(lhs)",
                "_PyLong_IsCompact((PyLongObject*)lhs)",
                "PyFloat_CheckExact(rhs)",
                f"!isnan({float_accessor}(rhs))",
            )
            division_fragments = (
                "compactlong_float_guard(lhs,rhs)"
                f"&&{float_accessor}(rhs)!=0.0",
            )
        if not _contains_in_order(normalized_base_guard, base_fragments):
            raise BinaryExtendRelationalIRError(
                "mixed arithmetic base guard source shape changed"
            )
        normalized_division_guard = _normalized_region_source(
            root, guard, overrides
        )
        if division and not any(
            fragment in normalized_division_guard
            for fragment in division_fragments
        ):
            raise BinaryExtendRelationalIRError(
                "mixed arithmetic division guard lost its nonzero premise"
            )

        provider_regions = tuple(
            region
            for region in index.regions
            if region.provenance_name == provider_name
            and region.region_kind == "function"
        )
        provider_selected: list[tuple[SourceEffectRegion, SourceEffect]] = []
        sequence_slots: tuple[str, ...] = ()
        if provider_regions:
            if len(provider_regions) != 1:
                raise BinaryExtendRelationalIRError(
                    "generic provider function is ambiguous"
                )
            provider = provider_regions[0]
            number_slots, sequence_slots, selected = _provider_slots(provider)
            provider_selected.extend((provider, effect) for effect in selected)
            route_regions: list[SourceEffectRegion] = [provider]
            dispatch_kind = (
                "BINARY_IOP1" if len(number_slots) == 2 else "BINARY_OP1"
            )
        elif provider_spec is not None:
            number_slots = provider_spec.number_slots
            dispatch_kind = provider_spec.dispatch_kind
            route_regions = []
            source_text_bindings.extend(provider_spec.source_bindings)
        else:
            raise BinaryExtendRelationalIRError(
                "generic provider has no source function or macro instance"
            )
        if len(number_slots) not in {1, 2}:
            raise BinaryExtendRelationalIRError(
                "mixed arithmetic provider has an unresolved slot sequence"
            )
        normal_slot = number_slots[-1]
        operation_by_slot = {
            "nb_add": "add",
            "nb_subtract": "subtract",
            "nb_multiply": "multiply",
            "nb_true_divide": "true-divide",
        }
        if operation_by_slot.get(normal_slot) != action_spec.operation:
            raise BinaryExtendRelationalIRError(
                "generic number slot disagrees with the fast C operator"
            )

        kind_type = {
            "exact-float": "PyFloat_Type",
            "exact-compact-long": "PyLong_Type",
        }
        lhs_type = _unique_region(
            index, kind_type[action_spec.lhs_kind], kinds=("initializer",)
        )
        rhs_type = _unique_region(
            index, kind_type[action_spec.rhs_kind], kinds=("initializer",)
        )
        lhs_table_effect = _required_binding(lhs_type, "tp_as_number")
        rhs_table_effect = _required_binding(rhs_type, "tp_as_number")
        lhs_table = _unique_region(
            index, lhs_table_effect.value, kinds=("initializer",)
        )
        rhs_table = _unique_region(
            index, rhs_table_effect.value, kinds=("initializer",)
        )
        if len(number_slots) == 2:
            inplace_slot = number_slots[0]
            if _binding(lhs_table, inplace_slot) is not None:
                raise BinaryExtendRelationalIRError(
                    "guard-selected left type gained a live in-place slot"
                )

        lhs_leaf_effect = _required_binding(lhs_table, normal_slot)
        rhs_leaf_effect = _required_binding(rhs_table, normal_slot)
        float_table = (
            lhs_table if action_spec.lhs_kind == "exact-float" else rhs_table
        )
        long_table = (
            rhs_table if action_spec.rhs_kind == "exact-compact-long"
            else lhs_table
        )
        float_leaf_effect = _required_binding(float_table, normal_slot)
        long_leaf_effect = _required_binding(long_table, normal_slot)
        float_leaf = _unique_region(
            index, float_leaf_effect.value, kinds=("function",)
        )
        long_leaf = _unique_region(
            index, long_leaf_effect.value, kinds=("function",)
        )

        float_source = _normalized_region_source(root, float_leaf, overrides)
        float_fragments = [
            "CONVERT_TO_DOUBLE(v,a);",
            "CONVERT_TO_DOUBLE(w,b);",
        ]
        if division:
            float_fragments.append(
                "if(b==0.0){PyErr_SetString(PyExc_ZeroDivisionError,"
                '"divisionbyzero");returnNULL;}'
            )
        float_fragments.extend((
            f"a=a{action_spec.operator}b;",
            "returnPyFloat_FromDouble(a);",
        ))
        if not _contains_in_order(float_source, tuple(float_fragments)):
            raise BinaryExtendRelationalIRError(
                "guard-selected float number method changed"
            )
        if (
            not long_leaf.effects
            or long_leaf.effects[0].kind != "call"
            or long_leaf.effects[0].subject != "CHECK_BINOP"
        ):
            raise BinaryExtendRelationalIRError(
                "mixed long method no longer rejects through CHECK_BINOP"
            )

        convert = _unique_region(
            index, "_Py_convert_int_to_double", kinds=("function",)
        )
        as_double = _unique_region(
            index, "PyLong_AsDouble", kinds=("function",)
        )
        compact_value = _unique_region(
            index, "_PyLong_CompactValue", kinds=("function",)
        )
        compact_test = _unique_region(
            index, "_PyLong_IsCompact", kinds=("function",)
        )
        direct_float_value = _unique_region(
            index, "PyFloat_AS_DOUBLE", kinds=("function",)
        )
        float_value_regions: list[SourceEffectRegion] = [direct_float_value]
        if float_accessor == "PyFloat_AsDouble":
            indirect_float_value = _unique_region(
                index, "PyFloat_AsDouble", kinds=("function",)
            )
            indirect_source = _normalized_region_source(
                root, indirect_float_value, overrides
            )
            if (
                "if(PyFloat_Check(op)){returnPyFloat_AS_DOUBLE(op);}"
                not in indirect_source
            ):
                raise BinaryExtendRelationalIRError(
                    "PyFloat_AsDouble lost its guarded exact-float payload path"
                )
            float_type = _unique_region(
                index, "PyFloat_Type", kinds=("initializer",)
            )
            predicate_bindings, _ = _prove_exact_type_implies_predicate(
                root=root,
                overrides=overrides,
                index=index,
                exact_type=float_type,
                predicate="PyFloat_Check",
            )
            source_text_bindings.extend(predicate_bindings)
            float_value_regions.append(indirect_float_value)

        long_zero_regions: list[SourceEffectRegion] = []
        if division and "!PyLong_IsZero(rhs)" in normalized_division_guard:
            public_long_zero = _unique_region(
                index, "PyLong_IsZero", kinds=("function",)
            )
            public_long_zero_source = _normalized_region_source(
                root, public_long_zero, overrides
            )
            if not _contains_in_order(
                public_long_zero_source,
                (
                    "if(!PyLong_Check(obj))",
                    "return-1;",
                    "return_PyLong_IsZero((PyLongObject*)obj);",
                ),
            ):
                raise BinaryExtendRelationalIRError(
                    "PyLong_IsZero lost its exact-long zero path"
                )
            internal_long_zero = _unique_region(
                index, "_PyLong_IsZero", kinds=("function",)
            )
            long_zero_regions.extend((public_long_zero, internal_long_zero))
        boxer = _unique_region(
            index, "PyFloat_FromDouble", kinds=("function",)
        )
        convert_source = _normalized_region_source(root, convert, overrides)
        as_double_source = _normalized_region_source(
            root, as_double, overrides
        )
        if not _contains_in_order(
            convert_source,
            (
                "if(PyLong_Check(obj))",
                "*dbl=PyLong_AsDouble(obj);",
                "if(*dbl==-1.0&&PyErr_Occurred())",
                "return0;",
            ),
        ) or not _contains_in_order(
            as_double_source,
            (
                "if(_PyLong_IsCompact((PyLongObject*)v))",
                "return(double)medium_value((PyLongObject*)v);",
            ),
        ):
            raise BinaryExtendRelationalIRError(
                "compact-long to double conversion path changed"
            )

        binary_op1 = _unique_region(index, "binary_op1", kinds=("function",))
        route_regions.extend((binary_op1,))
        if dispatch_kind == "BINARY_IOP1":
            binary_iop1 = _unique_region(
                index, "binary_iop1", kinds=("function",)
            )
            route_regions.append(binary_iop1)
        elif dispatch_kind != "BINARY_OP1":
            raise BinaryExtendRelationalIRError(
                "unsupported generic binary dispatch core"
            )

        selected_effects: list[tuple[SourceEffectRegion, SourceEffect]] = [
            (dispatch_table, provider_effect),
            *guard_selected,
            *provider_selected,
            (lhs_type, lhs_table_effect),
            (rhs_type, rhs_table_effect),
            (lhs_table, lhs_leaf_effect),
            (rhs_table, rhs_leaf_effect),
        ]
        semantic_regions = (
            *guard_regions,
            lhs_type,
            rhs_type,
            lhs_table,
            rhs_table,
            float_leaf,
            long_leaf,
            convert,
            as_double,
            compact_value,
            compact_test,
            *float_value_regions,
            *long_zero_regions,
            boxer,
            *route_regions,
        )
        for region in semantic_regions:
            selected_effects.extend((region, effect) for effect in region.effects)
        for name in (
                "CHECK_BINOP",
                "CONVERT_TO_DOUBLE",
                "PyLong_Check",
                "PyLong_CheckExact",
                "PyFloat_CheckExact",
                "BINARY_OP1",
                "BINARY_IOP1",
            ):
            source_text_bindings.extend(common_text_bindings[name])
        binding = index.bind_regions(
            "binary-extend-mixed-float-guard-selected-payload",
            tuple(dict.fromkeys((dispatch_table, *semantic_regions))),
            selected_effects=tuple(dict.fromkeys(selected_effects)),
            # The only retained runtime leaf is PyFloat_FromDouble, reached
            # with the same C double payload.  Its allocation internals need
            # no helper-specific denotation for this relational claim.
            reject_unknown_calls=False,
        )
        obligations = [
            "guard-selects-exact-float-and-exact-compact-long",
            "inplace-slot-absent-or-normal-provider-selected",
            "mixed-long-method-rejects-via-CHECK_BINOP",
            "compact-PyLong_AsDouble-equals-C-double-cast",
            "exact-float-accessor-reduces-to-direct-payload-read",
            "both-routes-call-PyFloat_FromDouble-with-identical-payload",
        ]
        if division:
            obligations.append(
                "guard-makes-generic-zero-division-branch-unreachable"
            )
        return BinaryExtendRowRelation(
            **base,
            number_slots=number_slots,
            sequence_slots=sequence_slots,
            selected_generic_leaf=float_leaf.provenance_name,
            selected_leaf_arguments=("lhs", "rhs"),
            relation_kind=(
                "guard-selected-mixed-float-c-payload-shared-boxer"
            ),
            status="source-derived-ready",
            diagnostic=None,
            source_binding=binding,
            source_text_bindings=tuple(dict.fromkeys(source_text_bindings)),
            semantic_operation=action_spec.operation,
            c_operator=action_spec.operator,
            guard_operand_kinds=(
                action_spec.lhs_kind, action_spec.rhs_kind
            ),
            result_boxer=action_spec.boxer,
            observable_projection=(
                "python-value+null-error-class+control;"
                "allocation-identity-and-private-state-quotiented"
            ),
            normalization_obligations=tuple(obligations),
        )
    except BinaryExtendRelationalIRError as error:
        return BinaryExtendRowRelation(
            **base,
            number_slots=(),
            sequence_slots=(),
            selected_generic_leaf=None,
            selected_leaf_arguments=(),
            relation_kind="unresolved-mixed-float-route",
            status="unresolved",
            diagnostic=str(error),
            source_binding=None,
            source_text_bindings=tuple(dict.fromkeys(source_text_bindings)),
            semantic_operation=action_spec.operation,
            c_operator=action_spec.operator,
            guard_operand_kinds=(
                action_spec.lhs_kind, action_spec.rhs_kind
            ),
            result_boxer=action_spec.boxer,
            observable_projection=None,
            normalization_obligations=(),
        )


def _exact_sequence_relation(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
    row_index: int,
    row: DescriptorRow,
    category: str,
    dispatch_table: SourceEffectRegion,
    provider_effect: SourceEffect,
) -> BinaryExtendRowRelation:
    provider_name = provider_effect.value
    base = dict(
        row_index=row_index,
        row_sha256=_row_sha256(row),
        source_line=row.source_line,
        oparg=row.oparg,
        category=category,
        guard=row.guard,
        action=row.action,
        lhs_type=row.lhs_type,
        rhs_type=row.rhs_type,
        generic_provider=provider_name,
    )
    if category != "exact-type-shared-leaf":
        return BinaryExtendRowRelation(
            **base,
            number_slots=(),
            sequence_slots=(),
            selected_generic_leaf=None,
            selected_leaf_arguments=(),
            relation_kind="unresolved-row-class",
            status="unresolved",
            diagnostic=(
                "row is not an exact-same-type shared-leaf candidate"
            ),
            source_binding=None,
            source_text_bindings=(),
        )
    try:
        installer = _exact_descriptor_installer_region(
            root=root, overrides=overrides, index=index
        )
        provider = _unique_region(index, provider_name, kinds=("function",))
        number_slots, sequence_slots, provider_selected = _provider_slots(
            provider
        )
        type_name = _strip_address(row.lhs_type)
        exact_type = _unique_region(index, type_name, kinds=("initializer",))

        type_selected: list[SourceEffect] = []
        number_table: SourceEffectRegion | None = None
        number_table_effect = _binding(exact_type, "tp_as_number")
        if number_table_effect is not None:
            type_selected.append(number_table_effect)
            number_table = _unique_region(
                index, number_table_effect.value, kinds=("initializer",)
            )
        if number_table is not None and any(
            _binding(number_table, slot) is not None for slot in number_slots
        ):
            raise BinaryExtendRelationalIRError(
                "guard-selected exact type has a live numeric slot before "
                "the sequence fallback"
            )

        sequence_table_effect = _required_binding(
            exact_type, "tp_as_sequence"
        )
        type_selected.append(sequence_table_effect)
        sequence_table = _unique_region(
            index, sequence_table_effect.value, kinds=("initializer",)
        )
        selected_slot: str | None = None
        selected_leaf_effect: SourceEffect | None = None
        for slot in sequence_slots:
            candidate = _binding(sequence_table, slot)
            if candidate is not None:
                selected_slot = slot
                selected_leaf_effect = candidate
                break
        if selected_leaf_effect is None or selected_slot is None:
            raise BinaryExtendRelationalIRError(
                "guard-selected exact type has no live sequence fallback"
            )
        selected_leaf = selected_leaf_effect.value
        if selected_leaf != row.action:
            raise BinaryExtendRelationalIRError(
                "descriptor action differs from the guard-selected generic leaf: "
                f"{row.action} != {selected_leaf}"
            )

        regions = tuple(dict.fromkeys((
            dispatch_table,
            installer,
            provider,
            exact_type,
            *(() if number_table is None else (number_table,)),
            sequence_table,
        )))
        selected = (
            (dispatch_table, provider_effect),
            *((installer, effect) for effect in installer.effects),
            *((provider, effect) for effect in provider_selected),
            *((exact_type, effect) for effect in type_selected),
            (sequence_table, selected_leaf_effect),
        )
        binding = index.bind_regions(
            "binary-extend-exact-type-sequence-shared-leaf",
            regions,
            selected_effects=selected,
            # Calls through BINARY_OP1/m->sq_concat/func are precisely the
            # source-level route being residualized.  Their target identity
            # is established by the aggregate bindings above and later by
            # the Clight identical-action certificate, not by an atomic
            # helper-meaning catalog.
            reject_unknown_calls=False,
        )
        return BinaryExtendRowRelation(
            **base,
            number_slots=number_slots,
            sequence_slots=sequence_slots,
            selected_generic_leaf=selected_leaf,
            selected_leaf_arguments=("lhs", "rhs"),
            relation_kind=(
                "guard-selected-exact-type-sequence-shared-c-leaf"
            ),
            status="source-derived-ready",
            diagnostic=None,
            source_binding=binding,
            source_text_bindings=(),
            observable_projection=(
                "selected-c-leaf-result+null-error+control;"
                "temporary-dispatch-refcounts-quotiented"
            ),
            normalization_obligations=(
                "installer-establishes-exact-lhs-and-rhs-types",
                "fast-and-generic-call-same-selected-c-leaf",
            ),
        )
    except BinaryExtendRelationalIRError as error:
        return BinaryExtendRowRelation(
            **base,
            number_slots=(),
            sequence_slots=(),
            selected_generic_leaf=None,
            selected_leaf_arguments=(),
            relation_kind="unresolved-exact-type-route",
            status="unresolved",
            diagnostic=str(error),
            source_binding=None,
            source_text_bindings=(),
        )


def _exact_numeric_relation(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
    row_index: int,
    row: DescriptorRow,
    category: str,
    dispatch_table: SourceEffectRegion,
    provider_effect: SourceEffect,
    provider_spec: _ProviderMacroSpec,
) -> BinaryExtendRowRelation:
    provider_name = provider_effect.value
    base = dict(
        row_index=row_index,
        row_sha256=_row_sha256(row),
        source_line=row.source_line,
        oparg=row.oparg,
        category=category,
        guard=row.guard,
        action=row.action,
        lhs_type=row.lhs_type,
        rhs_type=row.rhs_type,
        generic_provider=provider_name,
    )
    try:
        if (
            category != "exact-type-shared-leaf"
            or row.lhs_type != row.rhs_type
            or row.lhs_type == "NULL"
        ):
            raise BinaryExtendRelationalIRError(
                "row is not an exact-same-type numeric shared-leaf candidate"
            )
        type_name = _strip_address(row.lhs_type)
        installer = _exact_descriptor_installer_region(
            root=root, overrides=overrides, index=index
        )
        exact_type = _unique_region(index, type_name, kinds=("initializer",))
        number_table_effect = _required_binding(exact_type, "tp_as_number")
        number_table = _unique_region(
            index, number_table_effect.value, kinds=("initializer",)
        )
        selected_slot: str | None = None
        selected_leaf_effect: SourceEffect | None = None
        for slot in provider_spec.number_slots:
            candidate = _binding(number_table, slot)
            if candidate is not None:
                selected_slot = slot
                selected_leaf_effect = candidate
                break
        if selected_leaf_effect is None or selected_slot is None:
            raise BinaryExtendRelationalIRError(
                "guard-selected exact type has no live numeric slot"
            )
        selected_leaf = selected_leaf_effect.value
        if selected_leaf != row.action:
            raise BinaryExtendRelationalIRError(
                "descriptor action differs from the guard-selected generic leaf: "
                f"{row.action} != {selected_leaf}"
            )
        action = _unique_region(index, selected_leaf, kinds=("function",))
        extra_regions: list[SourceEffectRegion] = [installer]
        extra_selected: list[tuple[SourceEffectRegion, SourceEffect]] = [
            (installer, effect) for effect in installer.effects
        ]
        extra_text_bindings: tuple[BinaryExtendSourceTextBinding, ...] = ()
        obligations = [
            "installer-establishes-exact-lhs-and-rhs-types",
            "fast-and-generic-call-same-selected-c-leaf",
        ]
        if not _never_returns_notimplemented(root, action, overrides):
            normalized_action = _normalized_region_source(
                root, action, overrides
            )
            leading_rejection = re.search(
                r"if\(!(?P<predicate>[A-Za-z_][A-Za-z0-9_]*)"
                r"\((?P<left>[A-Za-z_][A-Za-z0-9_]*)\)\|\|!"
                r"(?P=predicate)\((?P<right>[A-Za-z_][A-Za-z0-9_]*)\)\)"
                r"\{Py_RETURN_NOTIMPLEMENTED;\}",
                normalized_action,
            )
            if (
                leading_rejection is None
                or leading_rejection.group("left")
                == leading_rejection.group("right")
                or normalized_action.count("Py_RETURN_NOTIMPLEMENTED") != 1
            ):
                raise BinaryExtendRelationalIRError(
                    "selected numeric leaf may return Py_NotImplemented under "
                    "the extracted exact-type guard"
                )
            extra_text_bindings, predicate_reason = (
                _prove_exact_type_implies_predicate(
                    root=root,
                    overrides=overrides,
                    index=index,
                    exact_type=exact_type,
                    predicate=leading_rejection.group("predicate"),
                )
            )
            feature_regions = tuple(
                region for region in index.regions
                if region.provenance_name == "PyType_HasFeature"
                and region.region_kind == "function"
            )
            if len(feature_regions) == 1:
                extra_regions.append(feature_regions[0])
                extra_selected.extend(
                    (feature_regions[0], effect)
                    for effect in feature_regions[0].effects
                )
            obligations.extend((
                f"exact-type-entails-leading-check:{predicate_reason}",
                "leading-Py_NotImplemented-branch-unreachable",
            ))

        binding = index.bind_regions(
            "binary-extend-exact-type-number-shared-leaf",
            (
                dispatch_table,
                exact_type,
                number_table,
                action,
                *extra_regions,
            ),
            selected_effects=(
                (dispatch_table, provider_effect),
                (exact_type, number_table_effect),
                (number_table, selected_leaf_effect),
                *((action, effect) for effect in action.effects),
                *extra_selected,
            ),
            # Both wrappers call the same selected leaf.  The leaf's internal
            # calls remain opaque; this relation needs only its strict result
            # classifier, checked above from every return statement.
            reject_unknown_calls=False,
        )
        return BinaryExtendRowRelation(
            **base,
            number_slots=provider_spec.number_slots,
            sequence_slots=(),
            selected_generic_leaf=selected_leaf,
            selected_leaf_arguments=("lhs", "rhs"),
            relation_kind=(
                "guard-selected-exact-type-number-shared-c-leaf"
            ),
            status="source-derived-ready",
            diagnostic=None,
            source_binding=binding,
            source_text_bindings=(
                *provider_spec.source_bindings,
                *extra_text_bindings,
            ),
            result_boxer=selected_leaf,
            observable_projection=(
                "selected-c-leaf-result+null-error+control;"
                "temporary-dispatch-refcounts-quotiented"
            ),
            normalization_obligations=tuple(obligations),
        )
    except BinaryExtendRelationalIRError as error:
        return BinaryExtendRowRelation(
            **base,
            number_slots=provider_spec.number_slots,
            sequence_slots=(),
            selected_generic_leaf=None,
            selected_leaf_arguments=(),
            relation_kind="unresolved-exact-type-numeric-route",
            status="unresolved",
            diagnostic=str(error),
            source_binding=None,
            source_text_bindings=provider_spec.source_bindings,
        )


def _repeat_relation(
    *,
    root: Path,
    overrides: Mapping[str, Path],
    index: SourceEffectIndex,
    row_index: int,
    row: DescriptorRow,
    category: str,
    dispatch_table: SourceEffectRegion,
    provider_effect: SourceEffect,
    action_spec: _RepeatActionSpec,
    check_binop_binding: BinaryExtendSourceTextBinding,
    pylong_check_binding: BinaryExtendSourceTextBinding,
) -> BinaryExtendRowRelation:
    provider_name = provider_effect.value
    base = dict(
        row_index=row_index,
        row_sha256=_row_sha256(row),
        source_line=row.source_line,
        oparg=row.oparg,
        category=category,
        guard=row.guard,
        action=row.action,
        lhs_type=row.lhs_type,
        rhs_type=row.rhs_type,
        generic_provider=provider_name,
    )
    try:
        if category != "integer-count-repeat" or row.guard != "NULL":
            raise BinaryExtendRelationalIRError(
                "row is not an exact-type sequence/count repeat candidate"
            )
        installer = _exact_descriptor_installer_region(
            root=root, overrides=overrides, index=index
        )
        operand_types = {"lhs": row.lhs_type, "rhs": row.rhs_type}
        sequence_type_ref = operand_types[action_spec.sequence_operand]
        count_type_ref = operand_types[action_spec.count_operand]
        if (
            sequence_type_ref in {"NULL", "&PyLong_Type"}
            or count_type_ref != "&PyLong_Type"
        ):
            raise BinaryExtendRelationalIRError(
                "repeat action operands disagree with exact sequence/int types"
            )

        provider = _unique_region(index, provider_name, kinds=("function",))
        number_slots, provider_sequence_slots, provider_selected = (
            _provider_slots(provider)
        )
        sequence_slots = (
            ("sq_repeat",)
            if provider_name == "PyNumber_Multiply"
            or action_spec.sequence_operand == "rhs"
            else ("sq_inplace_repeat", "sq_repeat")
        )
        if not set(sequence_slots) <= set(provider_sequence_slots):
            raise BinaryExtendRelationalIRError(
                "generic multiply provider lost its sequence-repeat fallback"
            )

        sequence_type = _unique_region(
            index,
            _strip_address(sequence_type_ref),
            kinds=("initializer",),
        )
        count_type = _unique_region(
            index, "PyLong_Type", kinds=("initializer",)
        )
        sequence_flags = _required_binding(sequence_type, "tp_flags")
        count_flags = _required_binding(count_type, "tp_flags")
        if (
            "Py_TPFLAGS_LONG_SUBCLASS" in " ".join(sequence_flags.arguments)
            or "Py_TPFLAGS_LONG_SUBCLASS" not in " ".join(count_flags.arguments)
        ):
            raise BinaryExtendRelationalIRError(
                "exact sequence/int type flags no longer separate PyLong_Check"
            )

        selected_effects: list[tuple[SourceEffectRegion, SourceEffect]] = [
            (dispatch_table, provider_effect),
            *((installer, effect) for effect in installer.effects),
            *((provider, effect) for effect in provider_selected),
            (sequence_type, sequence_flags),
            (count_type, count_flags),
        ]
        regions: list[SourceEffectRegion] = [
            dispatch_table, installer, provider, sequence_type, count_type
        ]

        def number_table(
            type_region: SourceEffectRegion,
        ) -> SourceEffectRegion | None:
            table_effect = _binding(type_region, "tp_as_number")
            if table_effect is None:
                return None
            selected_effects.append((type_region, table_effect))
            table = _unique_region(
                index, table_effect.value, kinds=("initializer",)
            )
            regions.append(table)
            return table

        sequence_number = number_table(sequence_type)
        count_number = number_table(count_type)
        if count_number is None:
            raise BinaryExtendRelationalIRError(
                "exact integer type lost its number-method table"
            )
        for slot in number_slots:
            sequence_slot = (
                None if sequence_number is None
                else _binding(sequence_number, slot)
            )
            count_slot = _binding(count_number, slot)
            if sequence_slot is not None:
                raise BinaryExtendRelationalIRError(
                    "exact sequence type gained a numeric multiply slot"
                )
            if slot == "nb_multiply":
                if count_slot is None or count_slot.value != "long_mul_method":
                    raise BinaryExtendRelationalIRError(
                        "exact integer multiply no longer reaches long_mul_method"
                    )
                selected_effects.append((count_number, count_slot))
            elif count_slot is not None:
                raise BinaryExtendRelationalIRError(
                    "exact integer gained an in-place multiply slot"
                )

        long_method = _unique_region(
            index, "long_mul_method", kinds=("function",)
        )
        if (
            tuple(effect.subject for effect in long_method.effects)
            != ("CHECK_BINOP", "( PyObject * ) long_mul ( ( PyLongObject * ) a , ( PyLongObject * ) b )", "long_mul")
        ):
            raise BinaryExtendRelationalIRError(
                "mixed-type long multiply rejection shape changed"
            )
        regions.append(long_method)
        selected_effects.extend(
            (long_method, effect) for effect in long_method.effects
        )

        sequence_table_effect = _required_binding(
            sequence_type, "tp_as_sequence"
        )
        selected_effects.append((sequence_type, sequence_table_effect))
        sequence_table = _unique_region(
            index, sequence_table_effect.value, kinds=("initializer",)
        )
        regions.append(sequence_table)
        selected_leaf_effect: SourceEffect | None = None
        for slot in sequence_slots:
            candidate = _binding(sequence_table, slot)
            if candidate is not None:
                selected_leaf_effect = candidate
                break
        if (
            selected_leaf_effect is None
            or selected_leaf_effect.value != action_spec.repeat_leaf
        ):
            raise BinaryExtendRelationalIRError(
                "fast repeat leaf differs from guard-selected generic sq_repeat"
            )
        selected_effects.append((sequence_table, selected_leaf_effect))

        count_sequence_effect = _binding(count_type, "tp_as_sequence")
        if count_sequence_effect is not None:
            raise BinaryExtendRelationalIRError(
                "exact integer unexpectedly has a sequence table"
            )

        repeat_dispatch = _unique_region(
            index, "sequence_repeat", kinds=("function",)
        )
        as_ssize = _unique_region(
            index, "PyNumber_AsSsize_t", kinds=("function",)
        )
        number_index = _unique_region(
            index, "_PyNumber_Index", kinds=("function",)
        )
        index_check = _unique_region(
            index, "_PyIndex_Check", kinds=("function",)
        )
        long_as_ssize = _unique_region(
            index, "PyLong_AsSsize_t", kinds=("function",)
        )
        if not (
            any(
                effect.kind == "call"
                and effect.subject == "PyNumber_AsSsize_t"
                and effect.arguments == ("n", "PyExc_OverflowError")
                for effect in repeat_dispatch.effects
            )
            and any(
                effect.kind == "call"
                and effect.subject == "_PyNumber_Index"
                for effect in as_ssize.effects
            )
            and any(
                effect.kind == "call"
                and effect.subject == "PyLong_AsSsize_t"
                for effect in as_ssize.effects
            )
            and any(
                effect.kind == "return"
                and "Py_NewRef" in effect.subject
                for effect in number_index.effects
            )
            and any(
                effect.kind == "read"
                and "nb_index" in effect.subject
                for effect in index_check.effects
            )
        ):
            raise BinaryExtendRelationalIRError(
                "exact-int generic count conversion normalization changed"
            )
        index_slot = _required_binding(count_number, "nb_index")
        selected_effects.append((count_number, index_slot))
        for region in (
            repeat_dispatch,
            as_ssize,
            number_index,
            index_check,
            long_as_ssize,
        ):
            regions.append(region)
            selected_effects.extend((region, effect) for effect in region.effects)

        binding = index.bind_regions(
            "binary-extend-exact-types-sequence-count-repeat",
            tuple(dict.fromkeys(regions)),
            selected_effects=tuple(selected_effects),
            # Meaning of the repeat leaf and the common count conversion is
            # deliberately opaque.  The selected source slice establishes
            # identical arguments/outcomes modulo balanced temporary
            # refcount traffic and exception-message text.
            reject_unknown_calls=False,
        )
        return BinaryExtendRowRelation(
            **base,
            number_slots=number_slots,
            sequence_slots=sequence_slots,
            selected_generic_leaf=action_spec.repeat_leaf,
            selected_leaf_arguments=(
                action_spec.sequence_operand,
                f"count({action_spec.count_operand})",
            ),
            relation_kind=(
                "guard-selected-exact-types-repeat-shared-c-leaf"
            ),
            status="source-derived-ready",
            diagnostic=None,
            source_binding=binding,
            source_text_bindings=(
                *action_spec.source_bindings,
                check_binop_binding,
                pylong_check_binding,
            ),
            observable_projection=(
                "repeat-result+null-error-class+control;"
                "balanced-temporary-refcounts-and-error-text-quotiented"
            ),
            normalization_obligations=(
                "installer-establishes-exact-lhs-and-rhs-types",
                "mixed-long-slot-rejects-before-sequence-fallback",
                "fast-and-generic-share-count-conversion-outcome",
                "fast-and-generic-call-same-repeat-leaf",
            ),
        )
    except BinaryExtendRelationalIRError as error:
        return BinaryExtendRowRelation(
            **base,
            number_slots=(),
            sequence_slots=(),
            selected_generic_leaf=None,
            selected_leaf_arguments=(),
            relation_kind="unresolved-repeat-route",
            status="unresolved",
            diagnostic=str(error),
            source_binding=None,
            source_text_bindings=action_spec.source_bindings,
        )


def build_binary_extend_relational_ir(
    cpython_root: Path,
    *,
    construction_report: BinaryExtendConstructionReport | None = None,
    source_overrides: Mapping[str, Path] | None = None,
) -> BinaryExtendRelationalIR:
    root = cpython_root.resolve()
    report = construction_report or build_binary_extend_construction_report(
        root
    )
    if descriptor_table_sha256(report.descriptor_rows) != (
        report.descriptor_table_sha256
    ):
        raise BinaryExtendRelationalIRError(
            "binary descriptor table digest is inconsistent"
        )
    overrides = {
        relative: path.resolve()
        for relative, path in (source_overrides or {}).items()
    }
    generated_configuration: tempfile.TemporaryDirectory[str] | None = None
    if "pyconfig.h" not in overrides and not (root / "pyconfig.h").is_file():
        generated_configuration, generated_pyconfig = (
            _configure_target_pyconfig(root)
        )
        overrides["pyconfig.h"] = generated_pyconfig
    files = tuple(
        relative
        for relative in _SOURCE_FILES
        if relative in overrides or (root / relative).is_file()
    )
    session = analyze_cpython_source_file(root, root / "Python/bytecodes.c")
    index = SourceEffectIndex.build(
        root,
        session.analyzer.lexer,
        files,
        source_overrides=overrides,
    )
    dispatch_table = _unique_region(
        index, "_PyEval_BinaryOps", kinds=("initializer",)
    )
    specialize_path = overrides.get(
        "Python/specialize.c", root / "Python/specialize.c"
    )
    specialize_source = specialize_path.read_text(errors="surrogateescape")
    action_categories = _action_macro_categories(specialize_source)
    arithmetic_action_specs = _arithmetic_action_specs(specialize_source)
    repeat_action_specs = _repeat_action_specs(specialize_source)
    abstract_path = overrides.get(
        "Objects/abstract.c", root / "Objects/abstract.c"
    )
    abstract_source = abstract_path.read_text(errors="surrogateescape")
    provider_macro_specs = _provider_macro_specs(abstract_source)
    longobject_path = overrides.get(
        "Objects/longobject.c", root / "Objects/longobject.c"
    )
    check_binop_binding, check_binop_source = _macro_definition_binding(
        source=longobject_path.read_text(errors="surrogateescape"),
        source_file="Objects/longobject.c",
        macro="CHECK_BINOP",
    )
    long_header_path = overrides.get(
        "Include/longobject.h", root / "Include/longobject.h"
    )
    pylong_check_binding, pylong_check_source = _macro_definition_binding(
        source=long_header_path.read_text(errors="surrogateescape"),
        source_file="Include/longobject.h",
        macro="PyLong_Check",
    )
    if (
        "Py_RETURN_NOTIMPLEMENTED" not in check_binop_source
        or "!PyLong_Check(v)" not in re.sub(r"\s+", "", check_binop_source)
        or "!PyLong_Check(w)" not in re.sub(r"\s+", "", check_binop_source)
        or "Py_TPFLAGS_LONG_SUBCLASS"
        not in pylong_check_source
    ):
        raise BinaryExtendRelationalIRError(
            "mixed-type long rejection predicate changed"
        )

    floatobject_path = overrides.get(
        "Objects/floatobject.c", root / "Objects/floatobject.c"
    )
    floatobject_source = floatobject_path.read_text(errors="surrogateescape")
    convert_binding, convert_source = _macro_definition_binding(
        source=floatobject_source,
        source_file="Objects/floatobject.c",
        macro="CONVERT_TO_DOUBLE",
    )
    long_check_binding, long_check_source = _macro_definition_binding(
        source=long_header_path.read_text(errors="surrogateescape"),
        source_file="Include/longobject.h",
        macro="PyLong_Check",
    )
    long_exact_binding, long_exact_source = _macro_definition_binding(
        source=long_header_path.read_text(errors="surrogateescape"),
        source_file="Include/longobject.h",
        macro="PyLong_CheckExact",
    )
    float_header_path = overrides.get(
        "Include/floatobject.h", root / "Include/floatobject.h"
    )
    float_exact_binding, float_exact_source = _macro_definition_binding(
        source=float_header_path.read_text(errors="surrogateescape"),
        source_file="Include/floatobject.h",
        macro="PyFloat_CheckExact",
    )
    binary_op1_bindings = _all_macro_definition_bindings(
        source=abstract_source,
        source_file="Objects/abstract.c",
        macro="BINARY_OP1",
    )
    binary_iop1_bindings = _all_macro_definition_bindings(
        source=abstract_source,
        source_file="Objects/abstract.c",
        macro="BINARY_IOP1",
    )
    pylong_from_int_binding, pylong_from_int_source = (
        _macro_definition_binding(
            source=longobject_path.read_text(errors="surrogateescape"),
            source_file="Objects/longobject.c",
            macro="PYLONG_FROM_INT",
        )
    )
    is_small_binding, is_small_source = _macro_definition_binding(
        source=longobject_path.read_text(errors="surrogateescape"),
        source_file="Objects/longobject.c",
        macro="IS_SMALL_INT",
    )
    medium_value_binding, medium_value_source = _macro_definition_binding(
        source=longobject_path.read_text(errors="surrogateescape"),
        source_file="Objects/longobject.c",
        macro="medium_value",
    )
    pycore_long_path = overrides.get(
        "Include/internal/pycore_long.h",
        root / "Include/internal/pycore_long.h",
    )
    small_predicate_binding, small_predicate_source = (
        _macro_definition_binding(
            source=pycore_long_path.read_text(errors="surrogateescape"),
            source_file="Include/internal/pycore_long.h",
            macro="_PY_IS_SMALL_INT",
        )
    )
    longrepr_file = "Include/cpython/longintrepr.h"
    longrepr_path = overrides.get(longrepr_file, root / longrepr_file)
    longrepr_lines = longrepr_path.read_text(
        errors="surrogateescape"
    ).splitlines()
    pyport_file = "Include/pyport.h"
    pyport_path = overrides.get(pyport_file, root / pyport_file)
    pyport_lines = pyport_path.read_text(errors="surrogateescape").splitlines()
    pyconfig_file = "pyconfig.h"
    pyconfig_path = overrides.get(pyconfig_file, root / pyconfig_file)
    pyconfig_lines = pyconfig_path.read_text(
        errors="surrogateescape"
    ).splitlines()
    def unique_line(lines: list[str], pattern: str, role: str) -> int:
        matches = tuple(
            line_number
            for line_number, line in enumerate(lines, start=1)
            if re.search(pattern, line)
        )
        if len(matches) != 1:
            raise BinaryExtendRelationalIRError(
                f"expected one {role} source line, got {len(matches)}"
            )
        return matches[0]

    longrepr_start = unique_line(
        longrepr_lines,
        r"^\s*#\s*if\s+PYLONG_BITS_IN_DIGIT\s*==\s*30\s*$",
        "30-bit PyLong branch",
    )
    longrepr_end = unique_line(
        longrepr_lines,
        r"^\s*#\s*define\s+PyLong_MASK\b",
        "PyLong mask",
    )
    pyport_start = unique_line(
        pyport_lines,
        r"^\s*#\s*ifndef\s+PYLONG_BITS_IN_DIGIT\s*$",
        "PyLong digit default",
    )
    pyport_end = unique_line(
        pyport_lines,
        r"^\s*#\s*define\s+PY_SSIZE_T_MIN\b",
        "Py_ssize_t minimum",
    )
    have_ssize_line = unique_line(
        pyconfig_lines,
        r"^\s*#\s*define\s+HAVE_SSIZE_T\s+1\s*$",
        "HAVE_SSIZE_T configuration",
    )
    size_t_line = unique_line(
        pyconfig_lines,
        r"^\s*#\s*define\s+SIZEOF_SIZE_T\s+8\s*$",
        "64-bit size_t configuration",
    )
    pointer_line = unique_line(
        pyconfig_lines,
        r"^\s*#\s*define\s+SIZEOF_VOID_P\s+8\s*$",
        "64-bit pointer configuration",
    )
    signed_word_bindings = (
        _source_text_binding(
            role="signed-word-abi:stwodigits-and-digit-parameters",
            source_file=longrepr_file,
            lines=longrepr_lines,
            start_line=longrepr_start,
            end_line=longrepr_end,
        ),
        _source_text_binding(
            role="signed-word-abi:Py_ssize_t-selection",
            source_file=pyport_file,
            lines=pyport_lines,
            start_line=pyport_start,
            end_line=pyport_end,
        ),
        _source_text_binding(
            role="signed-word-abi:HAVE_SSIZE_T",
            source_file=pyconfig_file,
            lines=pyconfig_lines,
            start_line=have_ssize_line,
            end_line=have_ssize_line,
        ),
        _source_text_binding(
            role="signed-word-abi:size-configuration",
            source_file=pyconfig_file,
            lines=pyconfig_lines,
            start_line=min(size_t_line, pointer_line),
            end_line=max(size_t_line, pointer_line),
        ),
    )
    normalized_pylong_from_int = re.sub(
        r"\s+", "", pylong_from_int_source
    ).replace("\\", "")
    signed_word_source = "\n".join((
        *longrepr_lines[longrepr_start - 1:longrepr_end],
        *pyport_lines[pyport_start - 1:pyport_end],
        pyconfig_lines[have_ssize_line - 1],
        *pyconfig_lines[
            min(size_t_line, pointer_line) - 1:max(size_t_line, pointer_line)
        ],
    ))
    if (
        "PyFloat_Check(obj)" not in re.sub(r"\s+", "", convert_source)
        or "_Py_convert_int_to_double(&(obj),&(dbl))<0"
        not in re.sub(r"\s+", "", convert_source)
        or "Py_IS_TYPE((op),&PyLong_Type)"
        not in re.sub(r"\s+", "", long_exact_source)
        or "Py_IS_TYPE((op),&PyFloat_Type)"
        not in re.sub(r"\s+", "", float_exact_source)
        or "Py_TPFLAGS_LONG_SUBCLASS" not in long_check_source
        or len(re.findall(r"#\s*define\s+BINARY_OP1\b", abstract_source)) != 2
        or len(re.findall(r"#\s*define\s+BINARY_IOP1\b", abstract_source)) != 2
        or not _contains_in_order(
            normalized_pylong_from_int,
            (
                "if(IS_SMALL_INT(ival))",
                "returnget_small_int((sdigit)(ival));",
                "if(-(INT_TYPE)PyLong_MASK<=(ival)"
                "&&(ival)<=(INT_TYPE)PyLong_MASK)",
                "return_PyLong_FromMedium((sdigit)(ival));",
                "UINT_TYPEabs_ival=(ival)<0?0U-(UINT_TYPE)(ival):"
                "(UINT_TYPE)(ival);",
                "PyLongObject*v=long_alloc(ndigits);",
                "return(PyObject*)v;",
            ),
        )
        or "_PY_IS_SMALL_INT(ival)" not in re.sub(
            r"\s+", "", is_small_source
        )
        or "((stwodigits)_PyLong_CompactValue(x))" not in re.sub(
            r"\s+", "", medium_value_source
        )
        or "-_PY_NSMALLNEGINTS<=(val)" not in re.sub(
            r"\s+", "", small_predicate_source
        ).replace("\\", "")
        or "typedef int64_t stwodigits;" not in signed_word_source
        or "#define PyLong_SHIFT    30" not in signed_word_source
        or "typedef ssize_t         Py_ssize_t;" not in signed_word_source
        or "#define HAVE_SSIZE_T 1" not in signed_word_source
        or "#define SIZEOF_SIZE_T 8" not in signed_word_source
    ):
        raise BinaryExtendRelationalIRError(
            "mixed float generic normalization macros changed"
        )
    common_arithmetic_text_bindings = {
        "CHECK_BINOP": (check_binop_binding,),
        "CONVERT_TO_DOUBLE": (convert_binding,),
        "PyLong_Check": (long_check_binding,),
        "PyLong_CheckExact": (long_exact_binding,),
        "PyFloat_CheckExact": (float_exact_binding,),
        "BINARY_OP1": binary_op1_bindings,
        "BINARY_IOP1": binary_iop1_bindings,
        "PYLONG_FROM_INT": (pylong_from_int_binding,),
        "IS_SMALL_INT": (is_small_binding,),
        "_PY_IS_SMALL_INT": (small_predicate_binding,),
        "medium_value": (medium_value_binding,),
        "signed-word-abi": signed_word_bindings,
    }

    rows: list[BinaryExtendRowRelation] = []
    for row_index, row in enumerate(report.descriptor_rows):
        category = _row_category(row, action_categories)
        provider_effect = _binding(dispatch_table, row.oparg)
        if provider_effect is None:
            rows.append(BinaryExtendRowRelation(
                row_index=row_index,
                row_sha256=_row_sha256(row),
                source_line=row.source_line,
                oparg=row.oparg,
                category=category,
                guard=row.guard,
                action=row.action,
                lhs_type=row.lhs_type,
                rhs_type=row.rhs_type,
                generic_provider="",
                number_slots=(),
                sequence_slots=(),
                selected_generic_leaf=None,
                selected_leaf_arguments=(),
                relation_kind="unresolved-generic-selector",
                status="unresolved",
                diagnostic="selector has no unique _PyEval_BinaryOps provider",
                source_binding=None,
                source_text_bindings=(),
            ))
            continue
        provider_name = provider_effect.value
        arithmetic_action = arithmetic_action_specs.get(row.action)
        provider_macro = provider_macro_specs.get(provider_name)
        if category == "compact-bitwise" and arithmetic_action is not None:
            rows.append(_compact_bitwise_relation(
                root=root,
                overrides=overrides,
                index=index,
                row_index=row_index,
                row=row,
                category=category,
                dispatch_table=dispatch_table,
                provider_effect=provider_effect,
                provider_spec=provider_macro,
                action_spec=arithmetic_action,
                common_text_bindings=common_arithmetic_text_bindings,
            ))
            continue
        if (
            category == "mixed-float-arithmetic"
            and arithmetic_action is not None
        ):
            rows.append(_mixed_float_relation(
                root=root,
                overrides=overrides,
                index=index,
                row_index=row_index,
                row=row,
                category=category,
                dispatch_table=dispatch_table,
                provider_effect=provider_effect,
                provider_spec=provider_macro,
                action_spec=arithmetic_action,
                common_text_bindings=common_arithmetic_text_bindings,
            ))
            continue
        repeat_action = repeat_action_specs.get(row.action)
        if category == "integer-count-repeat" and repeat_action is not None:
            rows.append(_repeat_relation(
                root=root,
                overrides=overrides,
                index=index,
                row_index=row_index,
                row=row,
                category=category,
                dispatch_table=dispatch_table,
                provider_effect=provider_effect,
                action_spec=repeat_action,
                check_binop_binding=check_binop_binding,
                pylong_check_binding=pylong_check_binding,
            ))
            continue
        provider_functions = tuple(
            region
            for region in index.regions
            if region.provenance_name == provider_name
            and region.region_kind == "function"
        )
        if (
            category == "exact-type-shared-leaf"
            and not provider_functions
            and provider_macro is not None
        ):
            rows.append(_exact_numeric_relation(
                root=root,
                overrides=overrides,
                index=index,
                row_index=row_index,
                row=row,
                category=category,
                dispatch_table=dispatch_table,
                provider_effect=provider_effect,
                provider_spec=provider_macro,
            ))
        else:
            rows.append(_exact_sequence_relation(
                root=root,
                overrides=overrides,
                index=index,
                row_index=row_index,
                row=row,
                category=category,
                dispatch_table=dispatch_table,
                provider_effect=provider_effect,
            ))

    row_tuple = tuple(rows)
    categories = tuple(sorted({row.category for row in row_tuple}))
    counts = tuple(
        (category, sum(row.category == category for row in row_tuple))
        for category in categories
    )
    semantic_sha256 = _digest({
        "schema_version": BINARY_EXTEND_RELATIONAL_IR_SCHEMA_VERSION,
        "cpython_version": report.cpython_version,
        "commit": report.commit,
        "descriptor_table_sha256": report.descriptor_table_sha256,
        "rows": tuple(row.semantic_sha256 for row in row_tuple),
        "classification_counts": counts,
    })
    result = BinaryExtendRelationalIR(
        schema_version=BINARY_EXTEND_RELATIONAL_IR_SCHEMA_VERSION,
        cpython_version=report.cpython_version,
        commit=report.commit,
        descriptor_table_sha256=report.descriptor_table_sha256,
        row_count=len(row_tuple),
        rows=row_tuple,
        classification_counts=counts,
        ready_relation_count=sum(
            row.status == "source-derived-ready" for row in row_tuple
        ),
        unresolved_relation_count=sum(
            row.status != "source-derived-ready" for row in row_tuple
        ),
        semantic_sha256=semantic_sha256,
    )
    result.validate()
    if generated_configuration is not None:
        generated_configuration.cleanup()
    return result
