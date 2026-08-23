"""Family-neutral grammar for normalized macro stack/cache layouts.

The grammar validates the syntax and ownership shape of every normalized
member. It deliberately has no opcode, family, uop, helper, or renderer
table: renderer capabilities may ask only for small typed properties of the
resulting layout IR.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import re

from ..effect_ir import digest
from .macro_effect_ir import MacroEffectIR, compose_macro_effect
from .normalize import NormalizedPart, NormalizedRule, NormalizedSlot


TYPED_LAYOUT_GRAMMAR_SCHEMA_VERSION = 1
TYPED_LAYOUT_GRAMMAR_ID = "typed-layout-grammar.normalized-members.v1"


@dataclass(frozen=True)
class LayoutConstraint:
    """One renderer-consumable property, independent of a leaf layout."""

    kind: str
    value: str


@dataclass(frozen=True)
class TypedLayoutIR:
    schema_version: int
    grammar_id: str
    action_mode: str
    macro_effect: MacroEffectIR
    parts: tuple[NormalizedPart, ...]
    annotations: tuple[str, ...]
    semantic_sha256: str = ""

    def with_identity(self) -> "TypedLayoutIR":
        payload = {
            "schema_version": self.schema_version,
            "grammar_id": self.grammar_id,
            "action_mode": self.action_mode,
            "macro_effect_semantic_sha256": self.macro_effect.semantic_sha256,
            "macro_effect_source_witness_sha256": (
                self.macro_effect.source_witness_sha256
            ),
            "parts": tuple(asdict(part) for part in self.parts),
            "annotations": self.annotations,
        }
        return replace(self, semantic_sha256=digest(payload))


@dataclass(frozen=True)
class TypedLayoutResult:
    status: str
    layout: TypedLayoutIR | None
    diagnostics: tuple[str, ...] = ()


_GUARD_ROLE = re.compile(r"guard:(?:[0-9]+(?:,[0-9]+)*)?")


def _valid_slot(slot: NormalizedSlot) -> bool:
    return (
        isinstance(slot.size, str)
        and isinstance(slot.peek, bool)
        and isinstance(slot.used, bool)
    )


def _guard_offsets(role: str) -> tuple[int, ...] | None:
    if _GUARD_ROLE.fullmatch(role) is None:
        return None
    payload = role.removeprefix("guard:")
    return () if not payload else tuple(int(item) for item in payload.split(","))


def _part_errors(part: NormalizedPart, ordinal: int) -> tuple[str, ...]:
    prefix = f"part[{ordinal}]"
    if not all(_valid_slot(slot) for slot in (*part.inputs, *part.outputs)):
        return (f"{prefix} contains an ill-typed stack slot",)
    if any(
        not isinstance(width, int) or isinstance(width, bool) or width <= 0
        for width in part.cache_widths
    ):
        return (f"{prefix} contains an invalid inline-cache width",)
    if any(not annotation for annotation in part.annotations):
        return (f"{prefix} contains an empty annotation",)

    if part.kind == "skip":
        if (
            part.role != "inline-cache-skip"
            or part.annotations
            or part.inputs
            or part.outputs
            or part.cache_widths
            or not isinstance(part.skip_size, int)
            or isinstance(part.skip_size, bool)
            or part.skip_size == 0
        ):
            return (f"{prefix} is not a typed inline-cache skip",)
        return ()
    if part.kind == "flush":
        if (
            part.role != "stack-materialization"
            or part.annotations
            or part.inputs
            or part.outputs
            or part.cache_widths
            or part.skip_size is not None
        ):
            return (f"{prefix} is not a typed stack materialization",)
        return ()
    if part.kind != "uop" or part.skip_size is not None:
        return (f"{prefix} has an unknown normalized member kind",)
    if part.role not in {"action", "cleanup-pop", "auxiliary"} and (
        _guard_offsets(part.role) is None
    ):
        return (f"{prefix} has an unknown typed uop role {part.role!r}",)
    if part.role == "cleanup-pop" and (
        part.annotations
        or part.cache_widths
        or len(part.inputs) != 1
        or part.outputs
        or part.inputs[0].peek
        or not part.inputs[0].used
    ):
        return (f"{prefix} is not a consuming one-slot cleanup",)
    return ()


def parse_typed_layout(rule: NormalizedRule) -> TypedLayoutResult:
    """Parse one layout, rejecting malformed roles and stack ownership."""

    diagnostics: list[str] = []
    if not rule.parts:
        diagnostics.append("normalized rule has no macro members")
    for ordinal, part in enumerate(rule.parts):
        diagnostics.extend(_part_errors(part, ordinal))

    macro_effect_result = compose_macro_effect(rule)
    if macro_effect_result.status != "ready":
        diagnostics.extend(macro_effect_result.diagnostics)

    action_positions = tuple(
        index for index, part in enumerate(rule.parts) if part.role == "action"
    )
    if rule.action.kind == "uop":
        if len(action_positions) != 1:
            diagnostics.append(
                "direct-uop layout must contain exactly one action member"
            )
        else:
            action = rule.parts[action_positions[0]]
            if (
                len(action.inputs) != rule.action.input_arity
                or len(action.outputs) != rule.action.output_arity
            ):
                diagnostics.append(
                    "action member arity differs from the extracted fast action"
                )
            if any(
                part.role == "cleanup-pop"
                for part in rule.parts[: action_positions[0]]
            ):
                diagnostics.append("cleanup precedes the direct action member")
    elif rule.action.kind == "macro":
        if action_positions:
            diagnostics.append(
                "expanded-macro layout must expose members, not a nested action"
            )
    else:
        diagnostics.append(f"unknown fast-action kind {rule.action.kind!r}")

    source_guard_offsets = {guard.stack_offsets for guard in rule.guards}
    for part in rule.parts:
        offsets = _guard_offsets(part.role)
        if offsets is not None and offsets not in source_guard_offsets:
            diagnostics.append(
                "guard member offsets lack a corresponding extracted guard: "
                f"{offsets!r}"
            )

    if diagnostics:
        return TypedLayoutResult(
            "rejected", None, tuple(dict.fromkeys(diagnostics))
        )
    annotations = tuple(
        sorted({annotation for part in rule.parts for annotation in part.annotations})
    )
    assert macro_effect_result.effect is not None
    return TypedLayoutResult(
        "ready",
        TypedLayoutIR(
            schema_version=TYPED_LAYOUT_GRAMMAR_SCHEMA_VERSION,
            grammar_id=TYPED_LAYOUT_GRAMMAR_ID,
            action_mode=rule.action.semantic_boundary,
            macro_effect=macro_effect_result.effect,
            parts=rule.parts,
            annotations=annotations,
        ).with_identity(),
    )


def layout_satisfies_constraints(
    layout: TypedLayoutIR,
    constraints: tuple[LayoutConstraint, ...],
) -> bool:
    """Evaluate the small typed constraint vocabulary fail-closed."""

    for constraint in constraints:
        if constraint.kind == "has-annotation":
            satisfied = constraint.value in layout.annotations
        elif constraint.kind == "lacks-annotation":
            satisfied = constraint.value not in layout.annotations
        else:
            return False
        if not satisfied:
            return False
    return True
