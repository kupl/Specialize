"""Name-erased composition of linear macro stack effects.

This module deliberately knows nothing about CPython opcode or uop names.  It
composes the typed roles produced by :mod:`normalize` and reports the logical
net transition.  Family adapters may impose a result type, but must not
enumerate complete guard/action/cleanup tuples.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json

from .normalize import NormalizedAction, NormalizedPart


STACK_COMPOSITION_SCHEMA_VERSION = 1


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class LinearStackComposition:
    schema_version: int
    protocol: str
    action_input_arity: int
    action_output_arity: int
    cleanup_pop_count: int
    guard_part_count: int
    cache_skip_width: int
    net_input_arity: int
    net_output_arity: int
    output_origins: tuple[str, ...]
    semantic_sha256: str


@dataclass(frozen=True)
class StackCompositionResult:
    composition: LinearStackComposition | None
    diagnostics: tuple[str, ...]

    @property
    def ready(self) -> bool:
        return self.composition is not None and not self.diagnostics


def _is_peek_one(part: NormalizedPart) -> bool:
    return (
        len(part.inputs) == 1
        and len(part.outputs) == 1
        and part.inputs[0].peek
        and part.outputs[0].peek
        and part.inputs[0].used
        and part.outputs[0].used
        and part.inputs[0].size == part.outputs[0].size
    )


def _is_consuming_pop(part: NormalizedPart) -> bool:
    return (
        len(part.inputs) == 1
        and not part.outputs
        and not part.inputs[0].peek
        and part.inputs[0].used
    )


def compose_linear_stack(
    parts: tuple[NormalizedPart, ...],
    action: NormalizedAction,
) -> StackCompositionResult:
    """Compose one action and zero or more typed cleanup pops.

    Neutral cache skips and a separate peek-only guard are accepted without
    fixing their concrete source spelling or split.  The result is rejected
    unless the whole sequence replaces one logical input with one logical
    output.  Extra action outputs must be retained copies of input zero and
    must be discharged by subsequent cleanup pops.
    """

    diagnostics: list[str] = []
    action_indices = tuple(
        index for index, part in enumerate(parts) if part.role == "action"
    )
    if len(action_indices) != 1:
        return StackCompositionResult(
            None,
            (f"stack protocol has {len(action_indices)} action parts, expected 1",),
        )
    action_index = action_indices[0]
    action_part = parts[action_index]

    guard_parts = tuple(part for part in parts if part.role.startswith("guard:"))
    cleanup_parts = tuple(part for part in parts if part.role == "cleanup-pop")
    skips = tuple(part for part in parts if part.kind == "skip")
    unsupported = tuple(
        part
        for part in parts
        if part.role not in {"action", "cleanup-pop", "inline-cache-skip"}
        and not part.role.startswith("guard:")
    )
    if unsupported:
        diagnostics.append("stack protocol contains an unsupported auxiliary effect")
    if len(guard_parts) > 1:
        diagnostics.append("stack protocol contains multiple separate guard parts")
    if any(not _is_peek_one(part) for part in guard_parts):
        diagnostics.append("separate guard is not a one-slot preserving peek")
    if any(not _is_consuming_pop(part) for part in cleanup_parts):
        diagnostics.append("cleanup is not a one-slot consuming pop")
    if any(index > action_index for index, part in enumerate(parts) if part.kind == "skip"):
        diagnostics.append("cache skip occurs after the semantic action")
    if any(
        index > action_index
        for index, part in enumerate(parts)
        if part.role.startswith("guard:")
    ):
        diagnostics.append("runtime guard occurs after the semantic action")
    if any(
        index < action_index
        for index, part in enumerate(parts)
        if part.role == "cleanup-pop"
    ):
        diagnostics.append("cleanup occurs before the semantic action")
    if any(part.skip_size is None or part.skip_size <= 0 for part in skips):
        diagnostics.append("cache skip has an invalid width")
    if (
        len(action_part.inputs) != action.input_arity
        or len(action_part.outputs) != action.output_arity
    ):
        diagnostics.append("action part arity differs from the extracted action")
    if action.input_arity != 1:
        diagnostics.append("truth-style linear stack composition requires one input")
    if action.output_arity < 1:
        diagnostics.append("semantic action produces no logical result")
    if len(action.output_origins) != action.output_arity:
        diagnostics.append("action output provenance is incomplete")

    cleanup_count = len(cleanup_parts)
    net_outputs = action.output_arity - cleanup_count
    if net_outputs != 1:
        diagnostics.append(
            "action and cleanup do not replace one input with one result"
        )

    if action.output_arity == 1:
        if cleanup_count:
            diagnostics.append("single-result action has an extra cleanup pop")
        protocol = "consuming-replace"
    else:
        if cleanup_count != action.output_arity - 1:
            diagnostics.append("retained action outputs are not fully cleaned up")
        if action.output_origins[:1] != ("fresh-result",):
            diagnostics.append("retaining action does not produce its result first")
        if any(
            origin != "input:0" for origin in action.output_origins[1:]
        ):
            diagnostics.append("extra action output is not retained input zero")
        protocol = "retained-input-then-pop"

    if diagnostics:
        return StackCompositionResult(None, tuple(diagnostics))

    payload = {
        "schema_version": STACK_COMPOSITION_SCHEMA_VERSION,
        "protocol": protocol,
        "action_input_arity": action.input_arity,
        "action_output_arity": action.output_arity,
        "cleanup_pop_count": cleanup_count,
        "guard_part_count": len(guard_parts),
        "cache_skip_width": sum(part.skip_size or 0 for part in skips),
        "net_input_arity": 1,
        "net_output_arity": net_outputs,
        "output_origins": action.output_origins,
    }
    return StackCompositionResult(
        LinearStackComposition(
            **payload,
            semantic_sha256=_digest(payload),
        ),
        (),
    )

