"""CompCert evidence for guard-selected normalized binary observations.

The first consumers are retained-input exact compact-integer, exact-float,
and exact-string ``COMPARE_OP``.  The frontend does not assign a handwritten
meaning to either direct uop or to the whole generic opcode.  Instead it:

* binds the two runtime guards and the installer route;
* follows only the same-exact-type generic ``tp_richcompare`` route;
* binds the exact type's rich-compare provider and only its guard-reachable
  branch;
* extracts the compiler's comparison-selector table; and
* lowers both reachable routes to one canonical Boolean comparison C action
  (six-way ordered comparison for numbers, equality plus negation for strings).

CompCert translates that action to Clight and Rocq checks equality of the fast
and generic action observations.  Generated Tier-1 evidence supplies the
retained two-input/one-output stack postlude.  The generic
``PyObject_RichCompare`` C-stack check remains an explicit resource
precondition; it is not erased or mislabeled as source-derived.
"""

from __future__ import annotations

import ast
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import re
import shutil

from .compcert_bridge import (
    GUARD_SELECTED_NORMALIZED_BINARY_CLIGHT_EVIDENCE_SCHEMA_VERSION,
    GUARD_SELECTED_NORMALIZED_BINARY_OBSERVATION_MODEL_ID,
    GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedNormalizedBinaryClightEvidence,
    _ALLOWED_COMPCERT_AXIOMS,
    _digest,
    _run,
    _sha256_file,
    render_identical_action_certificate,
)
from .generated_tier1_ir import (
    GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND,
    GeneratedTier1IRError,
    extract_generated_tier1_binary_postlude,
    validate_generated_tier1_binary_postlude,
)
from .generic_path_ir import GenericPathIR, _comparison_effect_index
from .ir import SkipPart, SpecializationRule, UopPart
from .opaque_binary_call_compcert import (
    OPAQUE_BINARY_POINTER_NULL_OBSERVATION,
    _macro_components,
)
from .source_effect_ir import SourceEffectRegion
from .templates.evidence import ComparisonEvidence


NORMALIZED_COMPACT_INT_COMPARISON_VARIANT = (
    "exact-compact-int-all-comparisons-retained"
)
NORMALIZED_EXACT_FLOAT_COMPARISON_VARIANT = (
    "exact-float-all-comparisons-retained"
)
NORMALIZED_EXACT_STRING_COMPARISON_VARIANT = (
    "exact-string-eq-ne-retained"
)
NORMALIZED_COMPACT_INT_COMPARISON_PROFILE = (
    "cpython.compare.exact-compact-int.guard-selected-selector-table."
    "canonical-bool.v1"
)
NORMALIZED_EXACT_FLOAT_COMPARISON_PROFILE = (
    "cpython.compare.exact-float.guard-selected-selector-table."
    "canonical-bool.v1"
)
NORMALIZED_EXACT_STRING_COMPARISON_PROFILE = (
    "cpython.compare.exact-string.guard-selected-eq-ne."
    "shared-unicode-equality.canonical-bool.v1"
)
NORMALIZED_COMPACT_INT_OPERAND_PROJECTION = (
    "exact-compact-long-to-py-ssize-value"
)
NORMALIZED_EXACT_FLOAT_OPERAND_PROJECTION = (
    "exact-float-to-c-double-value"
)
NORMALIZED_EXACT_STRING_OPERAND_PROJECTION = (
    "exact-string-identity-plus-shared-unicode-equality-result"
)
NORMALIZED_COMPARISON_SELECTOR_PROJECTION = (
    "compiler-compare-mask-and-richcompare-op-to-six-way-selector"
)
NORMALIZED_STRING_SELECTOR_PROJECTION = (
    "installer-eq-ne-selector-to-negate-bit"
)
NORMALIZED_COMPARISON_RESULT_PROJECTION = (
    "canonical-false-or-true-bool-tag"
)
NORMALIZED_COMPARISON_RESULT_OBSERVATION = (
    "success-canonical-bool-tag-retained"
)
NORMALIZED_COMPARISON_FAST_POSTLUDE = (
    "comparison-bit+bool-singleton+retained-inputs+two-exact-int-pops"
)
NORMALIZED_FLOAT_COMPARISON_FAST_POSTLUDE = (
    "comparison-bit+bool-singleton+retained-inputs+two-exact-float-pops"
)
NORMALIZED_STRING_COMPARISON_FAST_POSTLUDE = (
    "unicode-equality+bool-singleton+retained-inputs+two-exact-string-pops"
)
NORMALIZED_COMPARISON_GENERIC_POSTLUDE = (
    "richcompare+bool-normalization+steal-result+generic-two-pops"
)
COMPARISON_RECURSION_RESOURCE_PRECONDITION = (
    "the PyObject_RichCompare C-stack recursion check succeeds on the "
    "guard-selected generic route"
)

_NORMALIZED_COMPARISON_PROFILES = {
    "exact-compact-int": {
        "source_variant": NORMALIZED_COMPACT_INT_COMPARISON_VARIANT,
        "source_profile": NORMALIZED_COMPACT_INT_COMPARISON_PROFILE,
        "operand_projection": NORMALIZED_COMPACT_INT_OPERAND_PROJECTION,
        "fast_postlude": NORMALIZED_COMPARISON_FAST_POSTLUDE,
        "selector_projection": NORMALIZED_COMPARISON_SELECTOR_PROJECTION,
        "selector_values": tuple(range(6)),
        "render_kind": "ordered-scalar",
        "scalar_type": "long",
        "type_symbol": "PyLong_Type",
        "provider_symbol": "long_richcompare",
        "provider_roles": (
            "exact-int-type",
            "exact-int-richcompare",
            "compact-int-compare-branch",
        ),
    },
    "exact-float": {
        "source_variant": NORMALIZED_EXACT_FLOAT_COMPARISON_VARIANT,
        "source_profile": NORMALIZED_EXACT_FLOAT_COMPARISON_PROFILE,
        "operand_projection": NORMALIZED_EXACT_FLOAT_OPERAND_PROJECTION,
        "fast_postlude": NORMALIZED_FLOAT_COMPARISON_FAST_POSTLUDE,
        "selector_projection": NORMALIZED_COMPARISON_SELECTOR_PROJECTION,
        "selector_values": tuple(range(6)),
        "render_kind": "ordered-scalar",
        "scalar_type": "double",
        "type_symbol": "PyFloat_Type",
        "provider_symbol": "float_richcompare",
        "provider_roles": (
            "exact-float-type",
            "exact-float-richcompare",
        ),
    },
    "exact-string": {
        "source_variant": NORMALIZED_EXACT_STRING_COMPARISON_VARIANT,
        "source_profile": NORMALIZED_EXACT_STRING_COMPARISON_PROFILE,
        "operand_projection": NORMALIZED_EXACT_STRING_OPERAND_PROJECTION,
        "fast_postlude": NORMALIZED_STRING_COMPARISON_FAST_POSTLUDE,
        "selector_projection": NORMALIZED_STRING_SELECTOR_PROJECTION,
        "selector_values": (2, 3),
        "render_kind": "equality-negate-bit",
        "scalar_type": None,
        "type_symbol": "PyUnicode_Type",
        "provider_symbol": "PyUnicode_RichCompare",
        "provider_roles": (
            "exact-string-type",
            "exact-string-richcompare",
            "fast-string-equality-wrapper",
            "shared-unicode-equality-leaf",
        ),
    },
}


def _normalized_comparison_profile(
    installation_domain: str,
) -> dict[str, object]:
    try:
        return _NORMALIZED_COMPARISON_PROFILES[installation_domain]
    except KeyError as exc:
        raise CompCertBridgeError(
            "comparison domain has no normalized C profile: "
            + installation_domain
        ) from exc


def _normalized_comparison_profile_from_evidence(
    evidence: GuardSelectedNormalizedBinaryClightEvidence,
) -> tuple[str, dict[str, object]]:
    matches = tuple(
        (domain, profile)
        for domain, profile in _NORMALIZED_COMPARISON_PROFILES.items()
        if profile["source_variant"] == evidence.source_variant
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            "normalized comparison receipt has an unknown source variant"
        )
    return matches[0]

_OP_NAMES = ("Py_LT", "Py_LE", "Py_EQ", "Py_NE", "Py_GT", "Py_GE")
_OPERATOR_BY_NAME = {
    "Py_LT": "<",
    "Py_LE": "<=",
    "Py_EQ": "==",
    "Py_NE": "!=",
    "Py_GT": ">",
    "Py_GE": ">=",
}


def _normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _region_text(root: Path, region: SourceEffectRegion) -> str:
    lines = (root / region.span.source_file).read_text().splitlines()
    return "\n".join(
        lines[region.span.start_line - 1 : region.span.end_line]
    )


def _unique_region(
    index: object,
    name: str,
    *,
    kind: str,
) -> SourceEffectRegion:
    matches = tuple(
        region
        for region in index.regions
        if region.provenance_name == name and region.region_kind == kind
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"normalized binary route expected one {kind} {name}, "
            f"got {len(matches)}"
        )
    return matches[0]


def _binding(
    role: str,
    symbol: str,
    region: SourceEffectRegion,
) -> tuple[str, str, str, int, int, str]:
    return (
        role,
        symbol,
        region.span.source_file,
        region.span.start_line,
        region.span.end_line,
        region.source_hash,
    )


def _source_pattern_binding(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
    pattern: str,
) -> tuple[str, str, str, int, int, str]:
    source = (root / source_file).read_text()
    matches = tuple(re.finditer(pattern, source, re.MULTILINE | re.DOTALL))
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"normalized binary route expected one source fragment {symbol}"
        )
    match = matches[0]
    start = source.count("\n", 0, match.start()) + 1
    end = source.count("\n", 0, match.end()) + 1
    return (
        role,
        symbol,
        source_file,
        start,
        end,
        sha256(match.group(0).encode()).hexdigest(),
    )


def _source_binding_text(
    root: Path,
    binding: tuple[str, str, str, int, int, str],
) -> str:
    _role, _symbol, source_file, start, end, _content_hash = binding
    lines = (root / source_file).read_text().splitlines()
    return "\n".join(lines[start - 1 : end])


def _macro_definition_binding(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
) -> tuple[str, str, str, int, int, str]:
    lines = (root / source_file).read_text().splitlines()
    starts = tuple(
        line_number
        for line_number, line in enumerate(lines, start=1)
        if re.search(
            rf"^\s*#\s*define\s+{re.escape(symbol)}(?:\s|\()",
            line,
        )
    )
    if len(starts) != 1:
        raise CompCertBridgeError(
            f"normalized binary route expected one macro {symbol}"
        )
    start = starts[0]
    end = start
    while lines[end - 1].rstrip().endswith("\\"):
        if end >= len(lines):
            raise CompCertBridgeError(f"unterminated macro {symbol}")
        end += 1
    text = "\n".join(lines[start - 1 : end])
    return (
        role,
        symbol,
        source_file,
        start,
        end,
        sha256(text.encode()).hexdigest(),
    )


def _macro_definition_bindings(
    root: Path,
    *,
    role: str,
    symbol: str,
    source_file: str,
) -> tuple[tuple[str, str, str, int, int, str], ...]:
    lines = (root / source_file).read_text().splitlines()
    starts = tuple(
        line_number
        for line_number, line in enumerate(lines, start=1)
        if re.search(
            rf"^\s*#\s*define\s+{re.escape(symbol)}(?:\s|\()",
            line,
        )
    )
    if not starts:
        raise CompCertBridgeError(
            f"normalized binary route lost macro {symbol}"
        )
    bindings = []
    for ordinal, start in enumerate(starts, start=1):
        end = start
        while lines[end - 1].rstrip().endswith("\\"):
            if end >= len(lines):
                raise CompCertBridgeError(f"unterminated macro {symbol}")
            end += 1
        text = "\n".join(lines[start - 1 : end])
        bindings.append((
            role if len(starts) == 1 else f"{role}-{ordinal}",
            symbol,
            source_file,
            start,
            end,
            sha256(text.encode()).hexdigest(),
        ))
    return tuple(bindings)


def _guard_bindings(
    rule: SpecializationRule,
) -> tuple[tuple[str, tuple[int, ...], str, int, str], ...]:
    parts = {
        part.name: part for part in rule.parts if isinstance(part, UopPart)
    }
    bindings = tuple(
        (
            guard.uop,
            guard.stack_offsets,
            rule.source.file,
            parts[guard.uop].source_line,
            parts[guard.uop].body_sha256,
        )
        for guard in rule.guards
        if guard.stack_offsets and guard.uop in parts
    )
    if len(bindings) != len(rule.guards):
        raise CompCertBridgeError(
            "normalized binary runtime guard source binding changed"
        )
    return bindings


def _retained_compact_int_comparison_shape(
    rule: SpecializationRule,
) -> bool:
    if (
        rule.family != "COMPARE_OP"
        or rule.deopt.target != "COMPARE_OP"
        or len(rule.guards) != 2
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs != ("left", "right")
        or len(rule.fast_action.outputs) != 3
        or rule.runtime_effects
    ):
        return False
    if {
        (guard.predicate, guard.stack_offsets, guard.exit_kind)
        for guard in rule.guards
    } != {
        ("_PyLong_CheckExactAndCompact", (0,), "EXIT_IF"),
        ("_PyLong_CheckExactAndCompact", (1,), "EXIT_IF"),
    }:
        return False
    body = rule.fast_action.body
    if not (
        "_PyLong_CompactValue" in body
        and re.search(r"\bCOMPARISON_BIT\s*\(", body) is not None
        and "sign_ish & oparg" in body
        and "PyStackRef_True" in body
        and "PyStackRef_False" in body
    ):
        return False
    if body.count("_PyLong_CompactValue") != 2:
        return False
    parts = rule.parts
    if not (
        len(parts) == 6
        and isinstance(parts[0], UopPart)
        and isinstance(parts[1], UopPart)
        and isinstance(parts[2], SkipPart)
        and parts[2].size == 1
        and isinstance(parts[3], UopPart)
        and parts[3].name == rule.fast_action.uop
        and isinstance(parts[4], UopPart)
        and isinstance(parts[5], UopPart)
        and all(
            "PyStackRef_CLOSE_SPECIALIZED" in part.body_text
            and "_PyLong_ExactDealloc" in part.body_text
            for part in parts[4:]
        )
    ):
        return False
    return {parts[0].name, parts[1].name} == {
        guard.uop for guard in rule.guards
    }


def _retained_exact_float_comparison_shape(
    rule: SpecializationRule,
) -> bool:
    if (
        rule.family != "COMPARE_OP"
        or rule.deopt.target != "COMPARE_OP"
        or len(rule.guards) != 2
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs != ("left", "right")
        or len(rule.fast_action.outputs) != 3
        or rule.runtime_effects
    ):
        return False
    if {
        (guard.predicate, guard.stack_offsets, guard.exit_kind)
        for guard in rule.guards
    } != {
        ("PyFloat_CheckExact", (0,), "EXIT_IF"),
        ("PyFloat_CheckExact", (1,), "EXIT_IF"),
    }:
        return False
    body = rule.fast_action.body
    if not (
        body.count("PyFloat_AS_DOUBLE") == 2
        and re.search(r"\bCOMPARISON_BIT\s*\(", body) is not None
        and "sign_ish & oparg" in body
        and "PyStackRef_True" in body
        and "PyStackRef_False" in body
    ):
        return False
    parts = rule.parts
    if not (
        len(parts) == 6
        and isinstance(parts[0], UopPart)
        and isinstance(parts[1], UopPart)
        and isinstance(parts[2], SkipPart)
        and parts[2].size == 1
        and isinstance(parts[3], UopPart)
        and parts[3].name == rule.fast_action.uop
        and isinstance(parts[4], UopPart)
        and isinstance(parts[5], UopPart)
        and all(
            "PyStackRef_CLOSE_SPECIALIZED" in part.body_text
            and "_PyFloat_ExactDealloc" in part.body_text
            for part in parts[4:]
        )
    ):
        return False
    return {parts[0].name, parts[1].name} == {
        guard.uop for guard in rule.guards
    }


def _retained_exact_string_comparison_shape(
    rule: SpecializationRule,
) -> bool:
    if (
        rule.family != "COMPARE_OP"
        or rule.deopt.target != "COMPARE_OP"
        or len(rule.guards) != 2
        or rule.fast_action.kind != "uop"
        or rule.fast_action.helper is not None
        or rule.fast_action.semantic_operation is not None
        or rule.fast_action.inputs != ("left", "right")
        or len(rule.fast_action.outputs) != 3
        or rule.runtime_effects
    ):
        return False
    if {
        (guard.predicate, guard.stack_offsets, guard.exit_kind)
        for guard in rule.guards
    } != {
        ("PyUnicode_CheckExact", (0,), "EXIT_IF"),
        ("PyUnicode_CheckExact", (1,), "EXIT_IF"),
    }:
        return False
    body = rule.fast_action.body
    if not (
        body.count("_PyUnicode_Equal") == 1
        and "COMPARISON_NOT_EQUALS + eq" in body
        and "& oparg" in body
        and "PyStackRef_True" in body
        and "PyStackRef_False" in body
        and "Py_EQ" in body
        and "Py_NE" in body
    ):
        return False
    parts = rule.parts
    if not (
        len(parts) == 6
        and isinstance(parts[0], UopPart)
        and isinstance(parts[1], UopPart)
        and isinstance(parts[2], SkipPart)
        and parts[2].size == 1
        and isinstance(parts[3], UopPart)
        and parts[3].name == rule.fast_action.uop
        and isinstance(parts[4], UopPart)
        and isinstance(parts[5], UopPart)
        and all(
            "PyStackRef_CLOSE_SPECIALIZED" in part.body_text
            and "_PyUnicode_ExactDealloc" in part.body_text
            for part in parts[4:]
        )
    ):
        return False
    return {parts[0].name, parts[1].name} == {
        guard.uop for guard in rule.guards
    }


def _normalized_comparison_installation_domain(
    rule: SpecializationRule,
) -> str | None:
    if _retained_compact_int_comparison_shape(rule):
        return "exact-compact-int"
    if _retained_exact_float_comparison_shape(rule):
        return "exact-float"
    if _retained_exact_string_comparison_shape(rule):
        return "exact-string"
    return None


def _comparison_evidence_coherent(
    rule: SpecializationRule,
    evidence: ComparisonEvidence | None,
) -> bool:
    if (
        evidence is None
        or evidence.generic_operation != "compare"
        or not evidence.source_branch_facts
    ):
        return False
    shape_domain = _normalized_comparison_installation_domain(rule)
    if shape_domain is None or evidence.value_domain != shape_domain:
        return False
    expected_selector = (
        "comparison-is-eq-or-ne"
        if shape_domain == "exact-string"
        else "all-comparisons"
    )
    if evidence.selector_invariant != expected_selector:
        return False
    taken = tuple(
        condition
        for condition, branch_taken in evidence.source_branch_facts
        if branch_taken
    )
    if shape_domain == "exact-compact-int":
        return bool(
            any("PyLong_CheckExact" in condition for condition in taken)
            and any("_PyLong_IsCompact" in condition for condition in taken)
        )
    if shape_domain == "exact-float":
        return any("PyFloat_CheckExact" in condition for condition in taken)
    return bool(
        any("PyUnicode_CheckExact" in condition for condition in taken)
        and any(
            "cmp != Py_EQ" in condition
            and "Py_NE" in condition
            and not branch_taken
            for condition, branch_taken in evidence.source_branch_facts
        )
    )


def supports_guard_selected_normalized_binary(
    rule: SpecializationRule,
    evidence: ComparisonEvidence | None,
) -> bool:
    """Recognize a normalized binary relation from typed source shape."""

    return _comparison_evidence_coherent(rule, evidence)


def _safe_int_expression(expression: str, values: dict[str, int]) -> int:
    node = ast.parse(expression.strip(), mode="eval").body

    def visit(item: ast.AST) -> int:
        if isinstance(item, ast.Constant) and isinstance(item.value, int):
            return item.value
        if isinstance(item, ast.Name) and item.id in values:
            return values[item.id]
        if isinstance(item, ast.BinOp) and isinstance(item.op, ast.BitOr):
            return visit(item.left) | visit(item.right)
        raise CompCertBridgeError(
            f"unsupported comparison selector expression: {expression}"
        )

    return visit(node)


def _macro_integer(
    source: str,
    name: str,
    values: dict[str, int],
) -> int:
    matches = re.findall(
        rf"^\s*#\s*define\s+{re.escape(name)}\s+([^\n/]+?)\s*$",
        source,
        re.MULTILINE,
    )
    if len(matches) != 1:
        raise CompCertBridgeError(
            f"comparison selector integer macro changed: {name}"
        )
    return _safe_int_expression(matches[0], values)


def _extract_selector_cases(
    root: Path,
) -> tuple[
    tuple[tuple[int, int], ...],
    tuple[tuple[str, str, str, int, int, str], ...],
]:
    object_source = (root / "Include/object.h").read_text()
    code_source = (root / "Include/internal/pycore_code.h").read_text()
    compiler_source = (root / "Python/codegen.c").read_text()

    values: dict[str, int] = {}
    for name in _OP_NAMES:
        values[name] = _macro_integer(object_source, name, values)
    if tuple(values[name] for name in _OP_NAMES) != tuple(range(6)):
        raise CompCertBridgeError(
            "rich-comparison selector numbering changed"
        )
    for name in (
        "COMPARISON_UNORDERED",
        "COMPARISON_LESS_THAN",
        "COMPARISON_GREATER_THAN",
        "COMPARISON_EQUALS",
        "COMPARISON_NOT_EQUALS",
    ):
        values[name] = _macro_integer(code_source, name, values)

    bit_macro = _normalized(
        _macro_definition_text(root, "COMPARISON_BIT", "Include/internal/pycore_code.h")
    )
    if not re.search(
        r"1\s*<<\s*\(\s*2\s*\*\s*\(\s*\(\s*x\s*\)\s*>=\s*"
        r"\(\s*y\s*\)\s*\)\s*\+\s*\(\s*\(\s*x\s*\)\s*<=\s*"
        r"\(\s*y\s*\)\s*\)\s*\)",
        bit_macro,
    ):
        raise CompCertBridgeError("COMPARISON_BIT encoding changed")

    table_matches = tuple(re.finditer(
        r"static\s+const\s+int\s+compare_masks\s*\[\s*\]\s*=\s*"
        r"\{(?P<body>.*?)\}\s*;",
        compiler_source,
        re.MULTILINE | re.DOTALL,
    ))
    if len(table_matches) != 1:
        raise CompCertBridgeError("comparison mask table changed")
    entries = re.findall(
        r"\[\s*(Py_[A-Z]+)\s*\]\s*=\s*([^,]+),",
        table_matches[0].group("body"),
    )
    if {name for name, _ in entries} != set(_OP_NAMES):
        raise CompCertBridgeError("comparison mask table lost a selector")
    masks = {
        name: _safe_int_expression(expression, values)
        for name, expression in entries
    }

    relation_bits = {
        "less": values["COMPARISON_LESS_THAN"],
        "equal": values["COMPARISON_EQUALS"],
        "greater": values["COMPARISON_GREATER_THAN"],
    }
    expected = {
        "Py_LT": {"less"},
        "Py_LE": {"less", "equal"},
        "Py_EQ": {"equal"},
        "Py_NE": {"less", "greater"},
        "Py_GT": {"greater"},
        "Py_GE": {"greater", "equal"},
    }
    for name in _OP_NAMES:
        selected = {
            relation
            for relation, bit in relation_bits.items()
            if masks[name] & bit
        }
        if selected != expected[name]:
            raise CompCertBridgeError(
                f"comparison mask no longer agrees with {name}"
            )

    richcompare_macro = _normalized(
        _macro_definition_text(root, "Py_RETURN_RICHCOMPARE", "Include/object.h")
    )
    for name, operator in _OPERATOR_BY_NAME.items():
        if not re.search(
            rf"case\s+{name}\s*:\s*if\s*\(\s*\(\s*val1\s*\)\s*"
            rf"{re.escape(operator)}\s*\(\s*val2\s*\)\s*\)",
            richcompare_macro,
        ):
            raise CompCertBridgeError(
                f"Py_RETURN_RICHCOMPARE case changed: {name}"
            )

    cases = tuple(
        sorted((values[name], masks[name]) for name in _OP_NAMES)
    )
    bindings = (
        _source_pattern_binding(
            root,
            role="compiler-selector-table",
            symbol="compare_masks",
            source_file="Python/codegen.c",
            pattern=(
                r"static\s+const\s+int\s+compare_masks\s*\[\s*\]\s*=\s*"
                r"\{.*?\}\s*;"
            ),
        ),
        _source_pattern_binding(
            root,
            role="compiler-oparg-encoder",
            symbol="COMPARE_OP-oparg",
            source_file="Python/codegen.c",
            pattern=(
                r"ADDOP_I\s*\(\s*c\s*,\s*loc\s*,\s*COMPARE_OP\s*,\s*"
                r"\(\s*cmp\s*<<\s*5\s*\)\s*\|\s*compare_masks\s*"
                r"\[\s*cmp\s*\]\s*\)\s*;"
            ),
        ),
        _macro_definition_binding(
            root,
            role="fast-comparison-bit-encoding",
            symbol="COMPARISON_BIT",
            source_file="Include/internal/pycore_code.h",
        ),
        _macro_definition_binding(
            root,
            role="generic-richcompare-selector",
            symbol="Py_RETURN_RICHCOMPARE",
            source_file="Include/object.h",
        ),
        *tuple(
            _macro_definition_binding(
                root,
                role=f"comparison-op-{name.removeprefix('Py_').lower()}",
                symbol=name,
                source_file="Include/object.h",
            )
            for name in _OP_NAMES
        ),
        *tuple(
            _macro_definition_binding(
                root,
                role=f"comparison-mask-{name.removeprefix('COMPARISON_').lower()}",
                symbol=name,
                source_file="Include/internal/pycore_code.h",
            )
            for name in (
                "COMPARISON_UNORDERED",
                "COMPARISON_LESS_THAN",
                "COMPARISON_GREATER_THAN",
                "COMPARISON_EQUALS",
                "COMPARISON_NOT_EQUALS",
            )
        ),
    )
    return cases, bindings


def _macro_definition_text(root: Path, symbol: str, source_file: str) -> str:
    binding = _macro_definition_binding(
        root, role="temporary", symbol=symbol, source_file=source_file
    )
    _, _, _, start, end, _ = binding
    lines = (root / source_file).read_text().splitlines()
    return "\n".join(lines[start - 1 : end])


def _require_source_shapes(
    root: Path,
    *,
    installation_domain: str,
    action: SourceEffectRegion,
    generic_uop: SourceEffectRegion,
    wrapper: SourceEffectRegion,
    dispatcher: SourceEffectRegion,
    type_region: SourceEffectRegion,
    richcompare: SourceEffectRegion,
    comparison_leaf: SourceEffectRegion | None,
    fast_equality_wrapper: SourceEffectRegion | None,
    equality_leaf_source: str | None,
    truth_helper: SourceEffectRegion,
    specialize_function: SourceEffectRegion,
    set_opcode_function: SourceEffectRegion,
) -> None:
    action_text = _normalized(_region_text(root, action))
    generic_text = _normalized(_region_text(root, generic_uop))
    wrapper_text = _normalized(_region_text(root, wrapper))
    dispatcher_text = _normalized(_region_text(root, dispatcher))
    rich_text = _normalized(_region_text(root, richcompare))
    compare_text = (
        ""
        if comparison_leaf is None
        else _normalized(_region_text(root, comparison_leaf))
    )
    fast_equality_text = (
        ""
        if fast_equality_wrapper is None
        else _normalized(_region_text(root, fast_equality_wrapper))
    )
    equality_leaf_text = _normalized(equality_leaf_source or "")
    truth_text = _normalized(_region_text(root, truth_helper))
    specialize_text = _normalized(
        _region_text(root, specialize_function)
    )
    set_opcode_text = _normalized(
        _region_text(root, set_opcode_function)
    )

    def compact(text: str) -> str:
        return re.sub(r"\s+", "", text)

    action_compact = compact(action_text)
    generic_compact = compact(generic_text)
    wrapper_compact = compact(wrapper_text)
    dispatcher_compact = compact(dispatcher_text)
    rich_compact = compact(rich_text)
    compare_compact = compact(compare_text)
    fast_equality_compact = compact(fast_equality_text)
    equality_leaf_compact = compact(equality_leaf_text)
    truth_compact = compact(truth_text)
    specialize_compact = compact(specialize_text)
    set_opcode_compact = compact(set_opcode_text)

    common_checks = (
        "PyObject_RichCompare(left_o,right_o,oparg>>5)"
        in generic_compact,
        "if(oparg&16)" in generic_compact,
        "PyObject_IsTrue(res_o)" in generic_compact,
        "PyStackRef_True:PyStackRef_False" in generic_compact,
        '_Py_EnterRecursiveCallTstate(tstate,"incomparison")'
        in wrapper_compact,
        "do_richcompare(tstate,v,w,op)" in wrapper_compact,
        "_Py_LeaveRecursiveCallTstate(tstate)" in wrapper_compact,
        "Py_IS_TYPE(v,Py_TYPE(w))" in dispatcher_compact,
        "tp_richcompare" in dispatcher_text,
        "if(v==Py_True)" in truth_compact,
        "if(v==Py_False)" in truth_compact,
        "set_opcode(instr,specialized_opcode)" in specialize_compact,
        "instr->op.code=opcode" in set_opcode_compact,
        "op.arg" not in set_opcode_text,
        any(
            effect.kind == "bind"
            and effect.subject == "tp_richcompare"
            and effect.value == richcompare.provenance_name
            for effect in type_region.effects
        ),
    )
    if installation_domain == "exact-compact-int":
        domain_checks = (
            comparison_leaf is not None,
            fast_equality_wrapper is None,
            equality_leaf_source is None,
            action_text.count("_PyLong_CompactValue") == 2,
            "COMPARISON_BIT(ileft,iright)" in action_compact,
            "(sign_ish&oparg)?PyStackRef_True:PyStackRef_False"
            in action_compact,
            "long_compare((PyLongObject*)self,(PyLongObject*)other)"
            in rich_compact,
            "Py_RETURN_RICHCOMPARE(result,0,op)" in rich_compact,
            "_PyLong_BothAreCompact(a,b)" in compare_compact,
            compare_text.count("_PyLong_CompactValue") == 2,
            "_PyLong_CompactValue(a)-_PyLong_CompactValue(b)"
            in compare_compact,
        )
    elif installation_domain == "exact-float":
        domain_checks = (
            comparison_leaf is None,
            fast_equality_wrapper is None,
            equality_leaf_source is None,
            action_text.count("PyFloat_AS_DOUBLE") == 2,
            "PyFloat_AS_DOUBLE(left_o)" in action_compact,
            "PyFloat_AS_DOUBLE(right_o)" in action_compact,
            "COMPARISON_BIT(dleft,dright)" in action_compact,
            "(sign_ish&oparg)?PyStackRef_True:PyStackRef_False"
            in action_compact,
            "assert(PyFloat_Check(v))" in rich_compact,
            "i=PyFloat_AS_DOUBLE(v)" in rich_compact,
            "if(PyFloat_Check(w))j=PyFloat_AS_DOUBLE(w)" in rich_compact,
            "switch(op)" in rich_compact,
            "returnPyBool_FromLong(r)" in rich_compact,
            all(
                (
                    f"case{name}:r=i{operator}j;break;"
                    in rich_compact
                )
                for name, operator in _OPERATOR_BY_NAME.items()
            ),
        )
    elif installation_domain == "exact-string":
        domain_checks = (
            comparison_leaf is None,
            fast_equality_wrapper is not None,
            equality_leaf_source is not None,
            "_PyUnicode_Equal(left_o,right_o)" in action_compact,
            "(oparg>>5)==Py_EQ||(oparg>>5)==Py_NE" in action_compact,
            "eq==0||eq==1" in action_compact,
            "(oparg&0xf)==COMPARISON_NOT_EQUALS||"
            "(oparg&0xf)==COMPARISON_EQUALS" in action_compact,
            "COMPARISON_NOT_EQUALS+1==COMPARISON_EQUALS"
            in action_compact,
            "((COMPARISON_NOT_EQUALS+eq)&oparg)?"
            "PyStackRef_True:PyStackRef_False" in action_compact,
            "if(str1==str2){return1;}" in fast_equality_compact,
            "returnunicode_eq(str1,str2)" in fast_equality_compact,
            "if(!PyUnicode_Check(left)||!PyUnicode_Check(right))"
            in rich_compact,
            "if(left==right)" in rich_compact,
            "elseif(op==Py_EQ||op==Py_NE)" in rich_compact,
            "result=unicode_eq(left,right)" in rich_compact,
            "result^=(op==Py_NE)" in rich_compact,
            "returnPyBool_FromLong(result)" in rich_compact,
            equality_leaf_compact.count("return0") >= 2,
            "return(memcmp(data1,data2,len*kind)==0)"
            in equality_leaf_compact,
            fast_equality_text.count("unicode_eq") == 1,
            rich_text.count("unicode_eq") == 1,
        )
    else:
        raise CompCertBridgeError(
            "normalized comparison source checker received an unsupported "
            f"domain: {installation_domain}"
        )
    if not all((*common_checks, *domain_checks)):
        raise CompCertBridgeError(
            "guard-selected normalized comparison source route changed"
        )


def _extract_source_bindings(
    *,
    cpython_root: Path,
    rule: SpecializationRule,
    evidence: ComparisonEvidence,
    generic_path: GenericPathIR,
) -> tuple[
    SourceEffectRegion,
    tuple[tuple[str, str, str, int, int, str], ...],
    tuple[tuple[int, int], ...],
]:
    if not _comparison_evidence_coherent(rule, evidence):
        raise CompCertBridgeError(
            "rule lacks a guard-selected normalized binary shape"
        )
    if (
        not generic_path.resolved
        or generic_path.extraction_kind
        != "guard-directed-source-effect-slice"
        or generic_path.semantic_operation != "compare"
        or generic_path.value_domain != "comparison-source-slice"
        or generic_path.input_arity != 2
        or generic_path.output_arity != 3
        or tuple(
            item.contract_id for item in generic_path.semantic_frontier
        ) != (COMPARISON_RECURSION_RESOURCE_PRECONDITION,)
        or generic_path.diagnostics != ("relational-c-evidence-required",)
    ):
        raise CompCertBridgeError(
            "normalized binary evidence requires the deferred comparison path"
        )

    index = _comparison_effect_index(cpython_root)
    installation_domain = evidence.value_domain
    profile = _normalized_comparison_profile(installation_domain)
    action = _unique_region(
        index, rule.fast_action.uop, kind="op"
    )
    generic_uop = _unique_region(index, "_COMPARE_OP", kind="op")
    wrapper = _unique_region(index, "PyObject_RichCompare", kind="function")
    dispatcher = _unique_region(index, "do_richcompare", kind="function")
    type_region = _unique_region(
        index, str(profile["type_symbol"]), kind="initializer"
    )
    richcompare = _unique_region(
        index, str(profile["provider_symbol"]), kind="function"
    )
    comparison_leaf = (
        _unique_region(index, "long_compare", kind="function")
        if installation_domain == "exact-compact-int"
        else None
    )
    fast_equality_wrapper = (
        _unique_region(index, "_PyUnicode_Equal", kind="function")
        if installation_domain == "exact-string"
        else None
    )
    equality_leaf_binding = (
        _source_pattern_binding(
            cpython_root,
            role="shared-unicode-equality-leaf",
            symbol="unicode_eq",
            source_file="Objects/stringlib/eq.h",
            pattern=(
                r"Py_LOCAL_INLINE\s*\(\s*int\s*\)\s*"
                r"unicode_eq\s*\(\s*PyObject\s*\*\s*str1\s*,\s*"
                r"PyObject\s*\*\s*str2\s*\)\s*\{.*?"
                r"return\s*\(\s*memcmp\s*\(\s*data1\s*,\s*data2\s*,\s*"
                r"len\s*\*\s*kind\s*\)\s*==\s*0\s*\)\s*;\s*\}"
            ),
        )
        if installation_domain == "exact-string"
        else None
    )
    equality_leaf_source = (
        _source_binding_text(cpython_root, equality_leaf_binding)
        if equality_leaf_binding is not None
        else None
    )
    truth_helper = _unique_region(index, "PyObject_IsTrue", kind="function")
    specialize_function = _unique_region(
        index, "specialize", kind="function"
    )
    set_opcode_function = _unique_region(
        index, "set_opcode", kind="function"
    )
    installer = index.installing(rule.name)
    installs = tuple(
        effect
        for effect in installer.effects_of("install")
        if effect.value == rule.name
    )
    if len(installs) != 1:
        raise CompCertBridgeError(
            "normalized comparison installation route changed"
        )

    _require_source_shapes(
        cpython_root,
        installation_domain=installation_domain,
        action=action,
        generic_uop=generic_uop,
        wrapper=wrapper,
        dispatcher=dispatcher,
        type_region=type_region,
        richcompare=richcompare,
        comparison_leaf=comparison_leaf,
        fast_equality_wrapper=fast_equality_wrapper,
        equality_leaf_source=equality_leaf_source,
        truth_helper=truth_helper,
        specialize_function=specialize_function,
        set_opcode_function=set_opcode_function,
    )
    all_selector_cases, selector_bindings = _extract_selector_cases(
        cpython_root
    )
    selected_values = set(profile["selector_values"])
    selector_cases = tuple(
        item for item in all_selector_cases if item[0] in selected_values
    )

    if installation_domain == "exact-compact-int":
        assert comparison_leaf is not None
        provider_bindings = (
            _binding("exact-int-type", "PyLong_Type", type_region),
            _binding(
                "exact-int-richcompare", "long_richcompare", richcompare
            ),
            _binding(
                "compact-int-compare-branch", "long_compare", comparison_leaf
            ),
        )
    elif installation_domain == "exact-float":
        provider_bindings = (
            _binding("exact-float-type", "PyFloat_Type", type_region),
            _binding(
                "exact-float-richcompare", "float_richcompare", richcompare
            ),
        )
    else:
        assert fast_equality_wrapper is not None
        assert equality_leaf_binding is not None
        provider_bindings = (
            _binding("exact-string-type", "PyUnicode_Type", type_region),
            _binding(
                "exact-string-richcompare",
                "PyUnicode_RichCompare",
                richcompare,
            ),
            _binding(
                "fast-string-equality-wrapper",
                "_PyUnicode_Equal",
                fast_equality_wrapper,
            ),
            equality_leaf_binding,
        )

    bindings = (
        _binding("fast-action-entry", rule.fast_action.uop, action),
        _binding("generic-dispatch-uop", "_COMPARE_OP", generic_uop),
        _binding("generic-richcompare-wrapper", "PyObject_RichCompare", wrapper),
        _binding("generic-richcompare-dispatch", "do_richcompare", dispatcher),
        *provider_bindings,
        _binding("generic-bool-normalization", "PyObject_IsTrue", truth_helper),
        _binding("comparison-installation-route", installer.provenance_name, installer),
        _binding(
            "specialization-opcode-install-wrapper",
            "specialize",
            specialize_function,
        ),
        _binding(
            "specialization-opcode-only-write",
            "set_opcode",
            set_opcode_function,
        ),
        *selector_bindings,
        *_macro_definition_bindings(
            cpython_root,
            role="generic-bool-true-return",
            symbol="Py_RETURN_TRUE",
            source_file="Include/boolobject.h",
        ),
        *_macro_definition_bindings(
            cpython_root,
            role="generic-bool-false-return",
            symbol="Py_RETURN_FALSE",
            source_file="Include/boolobject.h",
        ),
    )
    return action, bindings, selector_cases


def render_normalized_comparison_slice(
    selector_cases: tuple[tuple[int, int], ...],
    *,
    installation_domain: str,
) -> str:
    """Render one canonical Boolean observation for both selected routes."""

    profile = _normalized_comparison_profile(installation_domain)
    values = tuple(value for value, _ in selector_cases)
    if values != profile["selector_values"]:
        raise CompCertBridgeError(
            "normalized comparison selector cases are not canonical"
        )
    if profile["render_kind"] == "equality-negate-bit":
        return """static int _CRISCompare(int same_object, int equal_payload, int negate) {
    int equal = same_object ? 1 : equal_payload;
    return negate ? !equal : equal;
}

int _CRISFast(int same_object, int equal_payload, int negate) {
    return _CRISCompare(same_object, equal_payload, negate);
}

int _CRISGeneric(int same_object, int equal_payload, int negate) {
    return _CRISCompare(same_object, equal_payload, negate);
}
"""
    # The extractor source-checks Py_LT..Py_GE as exactly 0..5.  Render the
    # numeric cases so Clight contains no CPython header assumptions.
    operator_by_value = {
        value: _OPERATOR_BY_NAME[name]
        for value, name in enumerate(_OP_NAMES)
    }
    cases = "\n".join(
        f"    case {value}: return left {operator_by_value[value]} right;"
        for value, _mask in selector_cases
    )
    scalar_type = str(profile["scalar_type"])
    selected = "    return _CRISCompare(left, right, selector);\n"
    return f"""static int _CRISCompare({scalar_type} left, {scalar_type} right, unsigned int selector) {{
    switch (selector) {{
{cases}
    default: return 0;
    }}
}}

int _CRISFast({scalar_type} left, {scalar_type} right, unsigned int selector) {{
{selected}}}

int _CRISGeneric({scalar_type} left, {scalar_type} right, unsigned int selector) {{
{selected}}}
"""


def build_guard_selected_normalized_binary_clight_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    comparison_evidence: ComparisonEvidence,
    generic_path: GenericPathIR,
    output_dir: Path,
    toolchain: CompCertToolchain,
) -> GuardSelectedNormalizedBinaryClightEvidence:
    """Compile and kernel-check one normalized binary observation."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    action, source_bindings, selector_cases = _extract_source_bindings(
        cpython_root=cpython_root,
        rule=rule,
        evidence=comparison_evidence,
        generic_path=generic_path,
    )
    macro_effect, action_part = _macro_components(
        rule, OPAQUE_BINARY_POINTER_NULL_OBSERVATION
    )
    guard_bindings = _guard_bindings(rule)
    try:
        generated_postlude = extract_generated_tier1_binary_postlude(
            cpython_root=cpython_root,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_kind=(
                GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND
            ),
            canonical_profile=(
                GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE
            ),
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "generated normalized-binary Tier-1 postlude changed"
        ) from exc

    installation_domain = comparison_evidence.value_domain
    profile = _normalized_comparison_profile(installation_domain)
    slice_text = render_normalized_comparison_slice(
        selector_cases,
        installation_domain=installation_domain,
    )
    stem = "GuardSelectedNormalizedBinaryClight"
    generated_dir = output_dir / "generated"
    common_dir = output_dir / "common"
    generated_dir.mkdir(parents=True, exist_ok=True)
    common_dir.mkdir(parents=True, exist_ok=True)
    c_path = generated_dir / f"{stem}.c"
    c_path.write_text(slice_text)
    clightgen_axioms = _run(
        [str(toolchain.clightgen), "-normalize", c_path.name],
        cwd=generated_dir,
    )
    clight_path = generated_dir / f"{stem}.v"
    if not clight_path.is_file():
        raise CompCertBridgeError(
            "clightgen did not produce normalized binary action AST"
        )

    common_source = (
        project_root
        / "tools/cpython_specialize/compcert/"
        "CompCertIdenticalActionObservation.v"
    )
    if not common_source.is_file():
        raise CompCertBridgeError(
            f"common identical-action proof is missing: {common_source}"
        )
    common_copy = common_dir / common_source.name
    shutil.copyfile(common_source, common_copy)
    certificate_path = generated_dir / f"{stem}Certificate.v"
    certificate_path.write_text(
        render_identical_action_certificate(generated_module=stem)
    )

    common_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            common_copy.name,
        ],
        cwd=common_dir,
    )
    generated_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(generated_dir), "ClightGenerated",
            clight_path.name,
        ],
        cwd=generated_dir,
    )
    certificate_axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(common_dir), "CRISCompCert",
            "-Q", str(generated_dir), "ClightGenerated",
            certificate_path.name,
        ],
        cwd=generated_dir,
    )

    evidence = GuardSelectedNormalizedBinaryClightEvidence(
        schema_version=(
            GUARD_SELECTED_NORMALIZED_BINARY_CLIGHT_EVIDENCE_SCHEMA_VERSION
        ),
        evidence_id="",
        status=(
            "clight-guard-selected-normalized-binary-observation-kernel-checked"
        ),
        helper=None,
        operation="compare",
        value_domain="comparison-source-slice",
        source_variant=str(profile["source_variant"]),
        fast_entry_symbol=rule.fast_action.uop,
        generic_dispatch_symbol="_COMPARE_OP",
        operand_projection_kind=str(profile["operand_projection"]),
        selector_projection_kind=str(profile["selector_projection"]),
        result_projection_kind=NORMALIZED_COMPARISON_RESULT_PROJECTION,
        result_observation_kind=(
            NORMALIZED_COMPARISON_RESULT_OBSERVATION
        ),
        selector_cases=selector_cases,
        resource_preconditions=(
            COMPARISON_RECURSION_RESOURCE_PRECONDITION,
        ),
        fast_source_file=action.span.source_file,
        fast_source_line=action.span.start_line,
        fast_source_end_line=action.span.end_line,
        fast_body_sha256=sha256(rule.fast_action.body.encode()).hexdigest(),
        fast_region_source_sha256=action.source_hash,
        source_normalization_profile=str(profile["source_profile"]),
        source_normalization_bindings=source_bindings,
        runtime_guard_source_bindings=guard_bindings,
        installation_source_facts=comparison_evidence.source_branch_facts,
        installation_semantic_sha256=_digest({
            "domain": comparison_evidence.value_domain,
            "selector": comparison_evidence.selector_invariant,
            "facts": comparison_evidence.source_branch_facts,
            "locations": comparison_evidence.installation_locations,
        }),
        fast_macro_source_file=rule.source.file,
        fast_macro_source_line=action_part.source_line,
        fast_macro_body_sha256=action_part.body_sha256,
        macro_effect_semantic_sha256=macro_effect.semantic_sha256,
        macro_effect_source_witness_sha256=(
            macro_effect.source_witness_sha256
        ),
        fast_postlude_source_protocol=str(profile["fast_postlude"]),
        generic_postlude_source_protocol=(
            NORMALIZED_COMPARISON_GENERIC_POSTLUDE
        ),
        canonical_postlude_profile=(
            GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE
        ),
        generated_postlude_ir=generated_postlude,
        generic_path_semantic_sha256=generic_path.semantic_sha256,
        generic_path_binding_sha256=generic_path.binding_sha256,
        observation_model_id=(
            GUARD_SELECTED_NORMALIZED_BINARY_OBSERVATION_MODEL_ID
        ),
        compcert_version=toolchain.version,
        clightgen_executable_sha256=_sha256_file(toolchain.clightgen),
        combined_slice_sha256=sha256(slice_text.encode()).hexdigest(),
        clight_ast_sha256=_sha256_file(clight_path),
        rocq_common_proof_sha256=_sha256_file(common_copy),
        rocq_common_proof_module=common_copy.stem,
        rocq_certificate_sha256=_sha256_file(certificate_path),
        rocq_certificate_module=certificate_path.stem,
        rocq_fast_generic_identity_theorem=(
            "extracted_fast_generic_clight_identity"
        ),
        rocq_checked_pair="extracted_checked_identical_action_pair",
        rocq_globalenv="extracted_action_globalenv",
        rocq_fast_globalenv_theorem="extracted_fast_globalenv_binding",
        rocq_generic_globalenv_theorem=(
            "extracted_generic_globalenv_binding"
        ),
        rocq_relational_theorem="extracted_action_execution_agreement",
        rocq_axioms=tuple(sorted(
            set(clightgen_axioms)
            | set(common_axioms)
            | set(generated_axioms)
            | set(certificate_axioms)
        )),
        contract_derivation_ready=True,
    )
    evidence = replace(evidence, evidence_id=evidence.expected_evidence_id())
    validate_guard_selected_normalized_binary_clight_evidence(evidence)
    return evidence


def validate_guard_selected_normalized_binary_clight_evidence(
    evidence: GuardSelectedNormalizedBinaryClightEvidence,
) -> None:
    """Fail closed on an incomplete normalized-binary receipt."""

    try:
        validate_generated_tier1_binary_postlude(
            evidence.generated_postlude_ir
        )
    except GeneratedTier1IRError as exc:
        raise CompCertBridgeError(
            "invalid generated normalized-binary Tier-1 receipt"
        ) from exc

    _installation_domain, profile = (
        _normalized_comparison_profile_from_evidence(evidence)
    )

    roles = tuple(item[0] for item in evidence.source_normalization_bindings)
    required_roles = {
        "fast-action-entry",
        "generic-dispatch-uop",
        "generic-richcompare-wrapper",
        "generic-richcompare-dispatch",
        "generic-bool-normalization",
        "comparison-installation-route",
        "specialization-opcode-install-wrapper",
        "specialization-opcode-only-write",
        "compiler-selector-table",
        "compiler-oparg-encoder",
        "fast-comparison-bit-encoding",
        "generic-richcompare-selector",
    }
    required_roles.update(profile["provider_roles"])
    required_roles.update(
        f"comparison-op-{name.removeprefix('Py_').lower()}"
        for name in _OP_NAMES
    )
    required_roles.update(
        f"comparison-mask-{name.removeprefix('COMPARISON_').lower()}"
        for name in (
            "COMPARISON_UNORDERED",
            "COMPARISON_LESS_THAN",
            "COMPARISON_GREATER_THAN",
            "COMPARISON_EQUALS",
            "COMPARISON_NOT_EQUALS",
        )
    )
    sha256_pattern = re.compile(r"[0-9a-f]{64}")
    hashes = (
        evidence.fast_body_sha256,
        evidence.fast_region_source_sha256,
        evidence.installation_semantic_sha256,
        evidence.fast_macro_body_sha256,
        evidence.macro_effect_semantic_sha256,
        evidence.macro_effect_source_witness_sha256,
        evidence.generated_postlude_ir.semantic_sha256,
        evidence.generated_postlude_ir.source_witness_sha256,
        evidence.generic_path_semantic_sha256,
        evidence.generic_path_binding_sha256,
        evidence.clightgen_executable_sha256,
        evidence.combined_slice_sha256,
        evidence.clight_ast_sha256,
        evidence.rocq_common_proof_sha256,
        evidence.rocq_certificate_sha256,
    )
    generated = evidence.generated_postlude_ir
    if (
        evidence.schema_version
        != GUARD_SELECTED_NORMALIZED_BINARY_CLIGHT_EVIDENCE_SCHEMA_VERSION
        or evidence.status
        != "clight-guard-selected-normalized-binary-observation-kernel-checked"
        or evidence.helper is not None
        or evidence.operation != "compare"
        or evidence.value_domain != "comparison-source-slice"
        or evidence.source_variant != profile["source_variant"]
        or evidence.operand_projection_kind
        != profile["operand_projection"]
        or evidence.selector_projection_kind
        != profile["selector_projection"]
        or evidence.result_projection_kind
        != NORMALIZED_COMPARISON_RESULT_PROJECTION
        or evidence.result_observation_kind
        != NORMALIZED_COMPARISON_RESULT_OBSERVATION
        or evidence.source_normalization_profile
        != profile["source_profile"]
        or evidence.resource_preconditions
        != (COMPARISON_RECURSION_RESOURCE_PRECONDITION,)
        or len(evidence.selector_cases) != len(profile["selector_values"])
        or tuple(value for value, _ in evidence.selector_cases)
        != profile["selector_values"]
        or not required_roles <= set(roles)
        or not any(
            role.startswith("generic-bool-true-return") for role in roles
        )
        or not any(
            role.startswith("generic-bool-false-return") for role in roles
        )
        or len(set(roles)) != len(roles)
        or any(
            not source_file
            or start < 1
            or end < start
            or sha256_pattern.fullmatch(content_hash) is None
            for _role, _symbol, source_file, start, end, content_hash
            in evidence.source_normalization_bindings
        )
        or len(evidence.runtime_guard_source_bindings) != 2
        or any(
            not stack_offsets
            or source_file != "Python/bytecodes.c"
            or source_line < 1
            or sha256_pattern.fullmatch(content_hash) is None
            for _uop, stack_offsets, source_file, source_line, content_hash
            in evidence.runtime_guard_source_bindings
        )
        or evidence.fast_postlude_source_protocol
        != profile["fast_postlude"]
        or evidence.generic_postlude_source_protocol
        != NORMALIZED_COMPARISON_GENERIC_POSTLUDE
        or evidence.canonical_postlude_profile
        != GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE
        or generated.canonical_kind
        != GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND
        or generated.canonical_profile
        != evidence.canonical_postlude_profile
        or generated.fast.error_transfer != "no-action-error-transfer"
        or generated.generic.error_transfer
        != "action-pop-two-before-interpreter-error-unwind"
        or generated.fast.cleanup_realization != "post-action-consumes-two"
        or generated.generic.cleanup_realization != "action-consumes-two"
        or evidence.observation_model_id
        != GUARD_SELECTED_NORMALIZED_BINARY_OBSERVATION_MODEL_ID
        or evidence.rocq_common_proof_module
        != "CompCertIdenticalActionObservation"
        or evidence.rocq_fast_generic_identity_theorem
        != "extracted_fast_generic_clight_identity"
        or evidence.rocq_checked_pair
        != "extracted_checked_identical_action_pair"
        or evidence.rocq_globalenv != "extracted_action_globalenv"
        or evidence.rocq_fast_globalenv_theorem
        != "extracted_fast_globalenv_binding"
        or evidence.rocq_generic_globalenv_theorem
        != "extracted_generic_globalenv_binding"
        or evidence.rocq_relational_theorem
        != "extracted_action_execution_agreement"
        or any(sha256_pattern.fullmatch(item) is None for item in hashes)
        or not set(evidence.rocq_axioms) <= _ALLOWED_COMPCERT_AXIOMS
        or not evidence.contract_derivation_ready
        or evidence.evidence_id != evidence.expected_evidence_id()
    ):
        raise CompCertBridgeError(
            "invalid or overstated guard-selected normalized-binary receipt"
        )


def validate_guard_selected_normalized_binary_macro_binding(
    rule: SpecializationRule,
    evidence: GuardSelectedNormalizedBinaryClightEvidence,
) -> None:
    """Bind one normalized-binary receipt to the exact current RuleIR."""

    validate_guard_selected_normalized_binary_clight_evidence(evidence)
    installation_domain, profile = (
        _normalized_comparison_profile_from_evidence(evidence)
    )
    macro_effect, action_part = _macro_components(
        rule, OPAQUE_BINARY_POINTER_NULL_OBSERVATION
    )
    current_guards = _guard_bindings(rule)
    derived_source_contract = (
        "compcert-guard-selected-normalized-binary:" + evidence.evidence_id
    )
    original_source_contract = f"trusted:uop:{rule.fast_action.uop}"
    if (
        _normalized_comparison_installation_domain(rule)
        != installation_domain
        or rule.fast_action.uop != evidence.fast_entry_symbol
        or rule.source.file != evidence.fast_macro_source_file
        or rule.fast_action.source_line != evidence.fast_source_line
        or action_part.source_line != evidence.fast_macro_source_line
        or action_part.body_text != rule.fast_action.body
        or sha256(rule.fast_action.body.encode()).hexdigest()
        != evidence.fast_body_sha256
        or action_part.body_sha256 != evidence.fast_macro_body_sha256
        or current_guards != evidence.runtime_guard_source_bindings
        or macro_effect.semantic_sha256
        != evidence.macro_effect_semantic_sha256
        or macro_effect.source_witness_sha256
        != evidence.macro_effect_source_witness_sha256
        or macro_effect.input_extent.key() != (2, 0, 0)
        or macro_effect.output_extent.key() != (1, 0, 0)
        or macro_effect.realization_kind != "retained-action-then-cleanup"
        or evidence.fast_postlude_source_protocol
        != profile["fast_postlude"]
        or evidence.generated_postlude_ir.fast.target != rule.name
        or evidence.generated_postlude_ir.fast.action_marker
        != rule.fast_action.uop
        or evidence.generated_postlude_ir.generic.target != rule.deopt.target
        or evidence.generated_postlude_ir.generic.action_marker
        != "_" + rule.deopt.target
        or rule.fast_action.trusted_contract
        not in {original_source_contract, derived_source_contract}
    ):
        raise CompCertBridgeError(
            "normalized-binary Clight receipt does not bind the current RuleIR"
        )
