"""Canonical stack/cache effects for a complete specialized macro.

CPython's cases generator may move ownership cleanup out of an action uop.
For example, the same binary specialization is represented as a consuming
``2 -> 1`` action in one revision and as ``2 -> 3`` followed by two pops in
another.  Renderer selection must not mistake that source-layout change for a
different semantic stack transition.

This module composes every normalized macro member.  It is deliberately
independent of opcode, family, helper, and renderer names.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import re

from ..effect_ir import digest
from .normalize import NormalizedPart, NormalizedRule, NormalizedSlot


MACRO_EFFECT_IR_SCHEMA_VERSION = 2
MACRO_EFFECT_GRAMMAR_ID = "macro-effect.stack-cache-algebra.v2"


@dataclass(frozen=True, order=True)
class StackExtent:
    """A small symbolic cardinality used by CPython stack declarations.

    The current cases-generator vocabulary contains constant slots, ``oparg``
    sized arrays, and optional ``oparg & 1`` slots.  Keeping coefficients
    typed makes equality and dominance checks exact instead of relying on
    source text.
    """

    constant: int = 0
    oparg: int = 0
    oparg_low_bit: int = 0

    def __add__(self, other: "StackExtent") -> "StackExtent":
        return StackExtent(
            self.constant + other.constant,
            self.oparg + other.oparg,
            self.oparg_low_bit + other.oparg_low_bit,
        )

    def __sub__(self, other: "StackExtent") -> "StackExtent":
        return StackExtent(
            self.constant - other.constant,
            self.oparg - other.oparg,
            self.oparg_low_bit - other.oparg_low_bit,
        )

    def value_at(self, oparg: int) -> int:
        if oparg < 0:
            raise ValueError("oparg must be non-negative")
        return (
            self.constant
            + self.oparg * oparg
            + self.oparg_low_bit * (oparg & 1)
        )

    def is_nonnegative(self) -> bool:
        """Whether this expression is non-negative for every oparg >= 0."""

        if self.oparg < 0:
            return False
        # Each parity class is affine.  With a non-negative slope its minimum
        # occurs at the first member of that class: zero or one.
        return self.value_at(0) >= 0 and self.value_at(1) >= 0

    def dominates(self, other: "StackExtent") -> bool:
        return (self - other).is_nonnegative()

    def key(self) -> tuple[int, int, int]:
        return (self.constant, self.oparg, self.oparg_low_bit)

    def render(self) -> str:
        terms: list[str] = []
        for coefficient, name in (
            (self.oparg, "oparg"),
            (self.oparg_low_bit, "(oparg&1)"),
        ):
            if coefficient == 1:
                terms.append(name)
            elif coefficient == -1:
                terms.append(f"-{name}")
            elif coefficient:
                terms.append(f"{coefficient}*{name}")
        if self.constant or not terms:
            terms.append(str(self.constant))
        return "+".join(terms).replace("+-", "-")


ZERO_EXTENT = StackExtent()
ONE_EXTENT = StackExtent(constant=1)


_OPARG = re.compile(r"oparg")
_OPARG_LOW_BIT = re.compile(r"oparg\s*&\s*1")


def extent_for_size(size: str) -> StackExtent:
    """Parse the normalized cases-generator slot-size vocabulary."""

    compact = " ".join(size.split())
    if compact == "":
        return ONE_EXTENT
    if _OPARG.fullmatch(compact):
        return StackExtent(oparg=1)
    if _OPARG_LOW_BIT.fullmatch(compact):
        return StackExtent(oparg_low_bit=1)
    raise ValueError(f"unsupported symbolic stack slot size: {size!r}")


def extent_for_slots(slots: tuple[NormalizedSlot, ...]) -> StackExtent:
    extent = ZERO_EXTENT
    for slot in slots:
        extent += extent_for_size(slot.size)
    return extent


@dataclass(frozen=True)
class MacroEffectIR:
    """One canonical macro transition plus its source-layout witness."""

    schema_version: int
    grammar_id: str
    input_extent: StackExtent
    output_extent: StackExtent
    net_extent: StackExtent
    cache_read_widths: tuple[int, ...]
    realization_kind: str
    action_member_count: int
    cleanup_member_count: int
    auxiliary_member_count: int
    guard_member_count: int
    cache_skip_width: int
    stack_materialization_count: int
    source_witness_sha256: str
    semantic_sha256: str = ""

    def semantic_payload(self) -> dict[str, object]:
        # The whole-macro stack transition and typed cache-read footprint are
        # semantic.  The action/cleanup split is retained only as a source
        # witness and cannot create a new proof meaning.
        return {
            "schema_version": self.schema_version,
            "grammar_id": self.grammar_id,
            "input_extent": asdict(self.input_extent),
            "output_extent": asdict(self.output_extent),
            "net_extent": asdict(self.net_extent),
            "cache_read_widths": self.cache_read_widths,
        }

    def with_identity(self) -> "MacroEffectIR":
        return replace(self, semantic_sha256=digest(self.semantic_payload()))

    def semantic_key(self) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
        return (self.input_extent.key(), self.output_extent.key())


@dataclass(frozen=True)
class MacroEffectResult:
    status: str
    effect: MacroEffectIR | None
    diagnostics: tuple[str, ...] = ()


@dataclass(frozen=True)
class MacroEffectConstraint:
    """The whole-macro stack transitions one renderer can materialize."""

    input_extent: StackExtent
    output_extent: StackExtent
    realization_kinds: tuple[str, ...]

    def canonical(self) -> "MacroEffectConstraint":
        return replace(
            self,
            realization_kinds=tuple(sorted(set(self.realization_kinds))),
        )

    def accepts(self, effect: MacroEffectIR) -> bool:
        canonical = self.canonical()
        return (
            effect.input_extent == canonical.input_extent
            and effect.output_extent == canonical.output_extent
            and effect.realization_kind in canonical.realization_kinds
        )

    def payload(self) -> dict[str, object]:
        canonical = self.canonical()
        return {
            "input_extent": canonical.input_extent.key(),
            "output_extent": canonical.output_extent.key(),
            "realization_kinds": canonical.realization_kinds,
        }


def macro_effect_satisfies_constraints(
    effect: MacroEffectIR,
    constraints: tuple[MacroEffectConstraint, ...],
) -> bool:
    return any(constraint.accepts(effect) for constraint in constraints)


def macro_effect_parameters(
    effect: MacroEffectIR,
) -> tuple[tuple[str, str], ...]:
    """Canonical semantic-atom parameters for a whole-macro transition."""

    return macro_extent_parameters(
        effect.input_extent,
        effect.output_extent,
        cache_read_widths=effect.cache_read_widths,
    )


def macro_extent_parameters(
    input_extent: StackExtent,
    output_extent: StackExtent,
    *,
    cache_read_widths: tuple[int, ...] = (),
) -> tuple[tuple[str, str], ...]:
    """Canonical parameters when a reviewed contract stores only extents."""

    return (
        ("input-constant", str(input_extent.constant)),
        ("input-oparg", str(input_extent.oparg)),
        ("input-oparg-low-bit", str(input_extent.oparg_low_bit)),
        ("output-constant", str(output_extent.constant)),
        ("output-oparg", str(output_extent.oparg)),
        ("output-oparg-low-bit", str(output_extent.oparg_low_bit)),
        ("cache-read-widths", repr(tuple(sorted(cache_read_widths)))),
    )


def _maximum_extent(
    left: StackExtent, right: StackExtent
) -> StackExtent | None:
    if left.dominates(right):
        return left
    if right.dominates(left):
        return right
    return None


def _realization_kind(
    rule: NormalizedRule,
    action_index: int | None,
) -> str:
    if action_index is None:
        return "expanded-sequence"
    cleanup_after = any(
        part.role == "cleanup-pop"
        for part in rule.parts[action_index + 1 :]
    )
    tail_stack_effect = any(
        part.role not in {"cleanup-pop", "inline-cache-skip"}
        and not part.role.startswith("guard:")
        and (
            extent_for_slots(part.inputs) != extent_for_slots(part.outputs)
        )
        for part in rule.parts[action_index + 1 :]
        if part.kind == "uop"
    )
    if cleanup_after and tail_stack_effect:
        return "retained-action-cleanup-with-tail"
    if cleanup_after:
        return "retained-action-then-cleanup"
    if tail_stack_effect:
        return "direct-action-with-tail"
    return "consuming-action"


def compose_macro_effect(rule: NormalizedRule) -> MacroEffectResult:
    """Compose action, cleanup, guards, skips, and auxiliary stack effects.

    The composition is fail-closed.  In particular, direct actions must have
    complete output provenance, cleanup may not precede a direct action, and
    every symbolic prefix deficit must have a total ordering over non-negative
    ``oparg`` values.  Guard-bearing members may also produce a success value;
    their full transition is composed rather than assumed to be peek-only.
    """

    diagnostics: list[str] = []
    action_positions = tuple(
        index for index, part in enumerate(rule.parts) if part.role == "action"
    )
    action_index = action_positions[0] if len(action_positions) == 1 else None
    if rule.action.kind == "uop" and len(action_positions) != 1:
        diagnostics.append(
            "direct macro effect requires exactly one action member"
        )
    if rule.action.kind == "macro" and action_positions:
        diagnostics.append("expanded macro effect contains a nested action member")
    if rule.action.kind not in {"uop", "macro"}:
        diagnostics.append(f"unknown fast action kind: {rule.action.kind!r}")
    if action_index is not None and any(
        part.role == "cleanup-pop" for part in rule.parts[:action_index]
    ):
        diagnostics.append("cleanup occurs before the semantic action")
    if rule.action.kind == "uop" and (
        len(rule.action.output_origins) != rule.action.output_arity
    ):
        diagnostics.append("direct action output provenance is incomplete")
    if action_index is not None:
        action_part = rule.parts[action_index]
        if (
            len(action_part.inputs) != rule.action.input_arity
            or len(action_part.outputs) != rule.action.output_arity
        ):
            diagnostics.append(
                "action member arity differs from the extracted action"
            )

    current = ZERO_EXTENT
    required = ZERO_EXTENT
    cleanup_extent = ZERO_EXTENT
    action_output_extent = ZERO_EXTENT
    part_payloads: list[dict[str, object]] = []
    for ordinal, part in enumerate(rule.parts):
        try:
            inputs = extent_for_slots(part.inputs)
            outputs = extent_for_slots(part.outputs)
        except ValueError as error:
            diagnostics.append(f"part[{ordinal}] {error}")
            continue
        # A member may both test a guard and perform the successful-path
        # transition (FOR_ITER and LOAD_GLOBAL use this form).  Its stack
        # effect therefore remains part of the macro composition; the role is
        # not assumed to mean "peek-only".
        if part.role == "cleanup-pop":
            cleanup_extent += inputs
        if part.role == "action":
            action_output_extent = outputs
        deficit = inputs - current
        maximum = _maximum_extent(required, deficit)
        if maximum is None:
            diagnostics.append(
                f"part[{ordinal}] symbolic stack deficit is not totally ordered"
            )
        else:
            required = maximum
        current += outputs - inputs
        part_payloads.append(
            {
                "kind": part.kind,
                "role": part.role,
                "annotations": part.annotations,
                "input_extent": inputs.key(),
                "output_extent": outputs.key(),
                "cache_widths": part.cache_widths,
                "skip_size": part.skip_size,
            }
        )

    output_extent = required + current
    if not required.is_nonnegative():
        diagnostics.append("composed macro input extent can be negative")
    if not output_extent.is_nonnegative():
        diagnostics.append("composed macro output extent can be negative")
    if action_index is not None and not action_output_extent.dominates(
        cleanup_extent
    ):
        diagnostics.append("cleanup consumes below the direct action outputs")
    if any(
        part.kind == "skip"
        and (part.skip_size is None or part.skip_size == 0)
        for part in rule.parts
    ):
        diagnostics.append("macro effect contains an invalid cache skip width")

    if diagnostics:
        return MacroEffectResult(
            "rejected", None, tuple(dict.fromkeys(diagnostics))
        )

    source_witness_sha256 = digest(
        {
            "grammar_id": MACRO_EFFECT_GRAMMAR_ID,
            "action_kind": rule.action.kind,
            "action_boundary": rule.action.semantic_boundary,
            "action_inputs": rule.action.input_arity,
            "action_outputs": rule.action.output_arity,
            "action_output_origins": rule.action.output_origins,
            "parts": part_payloads,
        }
    )
    effect = MacroEffectIR(
        schema_version=MACRO_EFFECT_IR_SCHEMA_VERSION,
        grammar_id=MACRO_EFFECT_GRAMMAR_ID,
        input_extent=required,
        output_extent=output_extent,
        net_extent=current,
        cache_read_widths=tuple(sorted(
            width
            for part in rule.parts
            for width in part.cache_widths
        )),
        realization_kind=_realization_kind(rule, action_index),
        action_member_count=len(action_positions),
        cleanup_member_count=sum(
            part.role == "cleanup-pop" for part in rule.parts
        ),
        auxiliary_member_count=sum(
            part.role == "auxiliary" for part in rule.parts
        ),
        guard_member_count=sum(
            part.role.startswith("guard:") for part in rule.parts
        ),
        cache_skip_width=sum(
            part.skip_size or 0 for part in rule.parts if part.kind == "skip"
        ),
        stack_materialization_count=sum(
            part.role == "stack-materialization" for part in rule.parts
        ),
        source_witness_sha256=source_witness_sha256,
    ).with_identity()
    return MacroEffectResult("ready", effect)
