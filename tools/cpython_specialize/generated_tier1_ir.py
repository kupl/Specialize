"""Source-bound observable postludes from generated Tier-1 C targets.

The bytecode DSL is the authoritative source for extraction, but CPython runs
the generated ``TARGET(...)`` bodies.  This module closes that provenance gap
without assigning a Python denotation to the action helper: it recognizes only
the small, observable success/error suffix of a binary target.

The IR deliberately records less than the whole interpreter target.  It binds
the exact generated target and error-label source, then retains only:

* where the result is stored;
* the stack-pointer delta on success;
* whether the two inputs are closed in the action or after it; and
* which generated error label is selected.

Guarded unary truth targets use the same principle.  Their generated C has
three equivalent stack realizations across CPython revisions: preserve an
already-canonical input, overwrite the current slot, or pop and push the
result.  The unary receipt records that realization, the generated cleanup
site, and that the guard transfers to the generic target before the action.

Unknown or mixed shapes fail closed.  In particular, merely finding a
``stack_pointer += -1`` token is not enough to issue a receipt.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re


GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION = 10
GENERATED_CASES_SOURCE_FILE = "Python/generated_cases.c.h"
GENERATED_RETAINED_BINARY_POSTLUDE_KIND = "retained-binary"
GENERATED_SUCCESS_ONLY_RETAINED_BINARY_POSTLUDE_KIND = (
    "retained-binary-success-only"
)
GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND = (
    "retained-fast-consuming-generic-binary-success-only"
)
GENERATED_CONSUMING_BINARY_POSTLUDE_KIND = "consuming-binary"
GENERATED_GUARDED_UNARY_TRUTH_POSTLUDE_KIND = "guarded-unary-truth"
GENERATED_STORE_SUBSCR_POSTLUDE_KIND = "consuming-ternary-to-zero"


class GeneratedTier1IRError(RuntimeError):
    """The generated C target no longer has a supported observable shape."""


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _line_number(source: str, offset: int) -> int:
    return source.count("\n", 0, offset) + 1


def _balanced_brace_end(source: str, open_offset: int) -> int:
    """Return one-past the matching brace, ignoring comments and strings."""

    if open_offset >= len(source) or source[open_offset] != "{":
        raise GeneratedTier1IRError("balanced block does not start at a brace")
    depth = 0
    index = open_offset
    state = "code"
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""
        if state == "line-comment":
            if char == "\n":
                state = "code"
        elif state == "block-comment":
            if char == "*" and next_char == "/":
                state = "code"
                index += 1
        elif state == "string":
            if char == "\\":
                index += 1
            elif char == '"':
                state = "code"
        elif state == "character":
            if char == "\\":
                index += 1
            elif char == "'":
                state = "code"
        else:
            if char == "/" and next_char == "/":
                state = "line-comment"
                index += 1
            elif char == "/" and next_char == "*":
                state = "block-comment"
                index += 1
            elif char == '"':
                state = "string"
            elif char == "'":
                state = "character"
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return index + 1
                if depth < 0:
                    break
        index += 1
    raise GeneratedTier1IRError("unterminated generated C block")


@dataclass(frozen=True)
class GeneratedSourceBinding:
    source_file: str
    start_line: int
    end_line: int
    start_offset: int
    end_offset: int
    content_sha256: str


@dataclass(frozen=True)
class GeneratedTier1TargetPostludeIR:
    target: str
    action_marker: str
    target_binding: GeneratedSourceBinding
    action_binding: GeneratedSourceBinding
    error_label: str | None
    error_label_binding: GeneratedSourceBinding | None
    error_transfer: str
    cleanup_realization: str
    cleanup_call_count: int
    cleanup_call_symbols: tuple[str, ...]
    cleanup_markers: tuple[str, ...]
    result_store_offset: int
    result_store_expression: str
    success_stack_delta: int
    success_dispatch: str
    semantic_sha256: str
    source_witness_sha256: str

    def semantic_payload(self) -> dict[str, object]:
        return {
            "target": self.target,
            "action_marker": self.action_marker,
            "error_label": self.error_label,
            "error_transfer": self.error_transfer,
            "cleanup_realization": self.cleanup_realization,
            "cleanup_call_count": self.cleanup_call_count,
            "cleanup_call_symbols": self.cleanup_call_symbols,
            "cleanup_markers": self.cleanup_markers,
            "result_store_offset": self.result_store_offset,
            "result_store_expression": self.result_store_expression,
            "success_stack_delta": self.success_stack_delta,
            "success_dispatch": self.success_dispatch,
        }

    def source_payload(self) -> dict[str, object]:
        return {
            "target_binding": asdict(self.target_binding),
            "action_binding": asdict(self.action_binding),
            "error_label_binding": (
                None
                if self.error_label_binding is None
                else asdict(self.error_label_binding)
            ),
        }

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratedTier1BinaryPostludeIR:
    schema_version: int
    canonical_kind: str
    canonical_profile: str
    fast: GeneratedTier1TargetPostludeIR
    generic: GeneratedTier1TargetPostludeIR
    semantic_sha256: str
    source_witness_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratedTier1StoreSubscrTargetIR:
    """Observable 3-to-0 suffix of one generated item-store TARGET.

    The action body itself is certified separately.  This receipt records
    only the generated interpreter effects that surround it: all three input
    stack references are consumed, no result is produced, both success and
    error commit the same stack delta, and the error edge reaches the ordinary
    interpreter unwind label.  ``cleanup_realization`` intentionally
    distinguishes an owned-input helper from three explicit closes without
    assigning a Python meaning to either action.
    """

    target: str
    action_marker: str
    target_binding: GeneratedSourceBinding
    action_binding: GeneratedSourceBinding
    error_label_binding: GeneratedSourceBinding | None
    cleanup_realization: str
    cleanup_call_symbols: tuple[str, ...]
    consuming_leaf: str | None
    logical_input_consumption: int
    logical_output_count: int
    success_stack_delta: int
    error_stack_delta: int | None
    error_transfer: str
    guard_deopt_target: str | None
    guard_deopt_count: int
    guard_deopt_before_action: bool
    success_dispatch: str
    semantic_sha256: str
    source_witness_sha256: str

    def semantic_payload(self) -> dict[str, object]:
        return {
            "target": self.target,
            "action_marker": self.action_marker,
            "cleanup_realization": self.cleanup_realization,
            "cleanup_call_symbols": self.cleanup_call_symbols,
            "consuming_leaf": self.consuming_leaf,
            "logical_input_consumption": self.logical_input_consumption,
            "logical_output_count": self.logical_output_count,
            "success_stack_delta": self.success_stack_delta,
            "error_stack_delta": self.error_stack_delta,
            "error_transfer": self.error_transfer,
            "guard_deopt_target": self.guard_deopt_target,
            "guard_deopt_count": self.guard_deopt_count,
            "guard_deopt_before_action": self.guard_deopt_before_action,
            "success_dispatch": self.success_dispatch,
        }

    def source_payload(self) -> dict[str, object]:
        return {
            "target_binding": asdict(self.target_binding),
            "action_binding": asdict(self.action_binding),
            "error_label_binding": (
                None
                if self.error_label_binding is None
                else asdict(self.error_label_binding)
            ),
        }

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratedTier1StoreSubscrPostludeIR:
    schema_version: int
    canonical_kind: str
    canonical_profile: str
    fast: GeneratedTier1StoreSubscrTargetIR
    generic: GeneratedTier1StoreSubscrTargetIR
    semantic_sha256: str
    source_witness_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratedTier1UnaryTargetPostludeIR:
    target: str
    action_marker: str | None
    action_binding_kind: str
    target_binding: GeneratedSourceBinding
    action_binding: GeneratedSourceBinding
    error_label: str | None
    error_label_binding: GeneratedSourceBinding | None
    error_transfer: str
    cleanup_realization: str
    cleanup_call_count: int
    cleanup_call_symbols: tuple[str, ...]
    cleanup_call_source_bindings: tuple[GeneratedSourceBinding, ...]
    cleanup_markers: tuple[str, ...]
    cleanup_frame_sync_kind: str
    cleanup_frame_stack_offset: int | None
    cleanup_frame_top_kind: str
    cleanup_frame_sync_source_bindings: tuple[GeneratedSourceBinding, ...]
    result_realization: str
    result_store_offset: int | None
    result_store_expression: str
    source_stack_deltas: tuple[int, ...]
    stack_memory_realization: str
    stack_mutation_source_bindings: tuple[GeneratedSourceBinding, ...]
    stack_memory_control_binding: GeneratedSourceBinding | None
    success_stack_delta: int
    guard_deopt_target: str | None
    guard_deopt_before_action: bool
    success_dispatch: str
    semantic_sha256: str
    source_witness_sha256: str

    def semantic_payload(self) -> dict[str, object]:
        return {
            "target": self.target,
            "action_marker": self.action_marker,
            "action_binding_kind": self.action_binding_kind,
            "error_label": self.error_label,
            "error_transfer": self.error_transfer,
            "cleanup_realization": self.cleanup_realization,
            "cleanup_call_count": self.cleanup_call_count,
            "cleanup_call_symbols": self.cleanup_call_symbols,
            "cleanup_markers": self.cleanup_markers,
            "cleanup_frame_sync_kind": self.cleanup_frame_sync_kind,
            "cleanup_frame_stack_offset": self.cleanup_frame_stack_offset,
            "cleanup_frame_top_kind": self.cleanup_frame_top_kind,
            "result_realization": self.result_realization,
            "result_store_offset": self.result_store_offset,
            "result_store_expression": self.result_store_expression,
            "source_stack_deltas": self.source_stack_deltas,
            "stack_memory_realization": self.stack_memory_realization,
            "success_stack_delta": self.success_stack_delta,
            "guard_deopt_target": self.guard_deopt_target,
            "guard_deopt_before_action": self.guard_deopt_before_action,
            "success_dispatch": self.success_dispatch,
        }

    def source_payload(self) -> dict[str, object]:
        return {
            "target_binding": asdict(self.target_binding),
            "action_binding": asdict(self.action_binding),
            "cleanup_call_source_bindings": tuple(
                asdict(binding)
                for binding in self.cleanup_call_source_bindings
            ),
            "cleanup_frame_sync_source_bindings": tuple(
                asdict(binding)
                for binding in self.cleanup_frame_sync_source_bindings
            ),
            "stack_mutation_source_bindings": tuple(
                asdict(binding)
                for binding in self.stack_mutation_source_bindings
            ),
            "stack_memory_control_binding": (
                None
                if self.stack_memory_control_binding is None
                else asdict(self.stack_memory_control_binding)
            ),
            "error_label_binding": (
                None
                if self.error_label_binding is None
                else asdict(self.error_label_binding)
            ),
        }

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratedTier1UnaryPostludeIR:
    schema_version: int
    canonical_kind: str
    canonical_profile: str
    fast: GeneratedTier1UnaryTargetPostludeIR
    generic: GeneratedTier1UnaryTargetPostludeIR
    semantic_sha256: str
    source_witness_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _validate_source_binding(binding: GeneratedSourceBinding) -> None:
    if (
        binding.source_file != GENERATED_CASES_SOURCE_FILE
        or binding.start_line < 1
        or binding.end_line < binding.start_line
        or binding.start_offset < 0
        or binding.end_offset <= binding.start_offset
        or re.fullmatch(r"[0-9a-f]{64}", binding.content_sha256) is None
    ):
        raise GeneratedTier1IRError("invalid generated source binding")


def validate_generated_tier1_binary_postlude(
    ir: GeneratedTier1BinaryPostludeIR,
) -> None:
    """Validate hashes and the cross-target observable invariants."""

    for target in (ir.fast, ir.generic):
        _validate_source_binding(target.target_binding)
        _validate_source_binding(target.action_binding)
        if target.error_label_binding is not None:
            _validate_source_binding(target.error_label_binding)
        expected_cleanup_count = (
            0
            if target.cleanup_realization == "action-helper-consumes-two"
            else 2
        )
        if (
            target.cleanup_realization not in {
                "action-consumes-two",
                "action-helper-consumes-two",
                "post-action-consumes-two",
            }
            or target.error_transfer not in {
                "interpreter-error-unwind",
                "pop-two-then-interpreter-error-unwind",
                "action-pop-two-before-interpreter-error-unwind",
                "no-action-error-transfer",
            }
            or target.cleanup_call_count != expected_cleanup_count
            or len(target.cleanup_call_symbols)
            != target.cleanup_call_count
            or target.result_store_offset != -2
            or target.success_stack_delta != -1
            or target.success_dispatch != "DISPATCH"
            or target.semantic_sha256 != _digest(target.semantic_payload())
            or target.source_witness_sha256 != _digest(target.source_payload())
        ):
            raise GeneratedTier1IRError(
                "invalid generated target postlude receipt"
            )
    if not _binary_postlude_dialect_is_valid(
        ir.canonical_kind, ir.fast, ir.generic
    ):
        raise GeneratedTier1IRError("unknown canonical binary postlude profile")
    semantic_payload = {
        "schema_version": ir.schema_version,
        "canonical_kind": ir.canonical_kind,
        "canonical_profile": ir.canonical_profile,
        "fast": ir.fast.semantic_payload(),
        "generic": ir.generic.semantic_payload(),
    }
    source_payload = {
        "schema_version": ir.schema_version,
        "fast": ir.fast.source_payload(),
        "generic": ir.generic.source_payload(),
    }
    if (
        ir.schema_version != GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION
        or ir.fast.result_store_offset != ir.generic.result_store_offset
        or ir.fast.success_stack_delta != ir.generic.success_stack_delta
        or ir.generic.cleanup_call_count != 2
        or ir.semantic_sha256 != _digest(semantic_payload)
        or ir.source_witness_sha256 != _digest(source_payload)
    ):
        raise GeneratedTier1IRError(
            "invalid generated binary postlude receipt"
        )


def validate_generated_tier1_store_subscr_postlude(
    ir: GeneratedTier1StoreSubscrPostludeIR,
) -> None:
    """Validate a generated 3-to-0 item-store observation receipt."""

    allowed_realizations = {
        "owned-two-plus-close-container",
        "steal-value-plus-close-index-container",
        "explicit-close-three",
    }
    for target in (ir.fast, ir.generic):
        _validate_source_binding(target.target_binding)
        _validate_source_binding(target.action_binding)
        if target.error_label_binding is not None:
            _validate_source_binding(target.error_label_binding)
        expected_explicit_closes = {
            "owned-two-plus-close-container": 2,
            "steal-value-plus-close-index-container": 2,
            "explicit-close-three": 3,
        }.get(target.cleanup_realization)
        has_error_unwind = (
            target.error_label_binding is not None
            and target.error_stack_delta == -3
            and target.error_transfer == "interpreter-error-unwind"
        )
        is_success_only_list_store = (
            target.cleanup_realization
            == "steal-value-plus-close-index-container"
            and target.error_label_binding is None
            and target.error_stack_delta is None
            and target.error_transfer == "none-success-only"
        )
        if (
            target.cleanup_realization not in allowed_realizations
            or len(target.cleanup_call_symbols) != expected_explicit_closes
            or (
                target.cleanup_realization
                == "owned-two-plus-close-container"
                and target.consuming_leaf is None
            )
            or (
                target.cleanup_realization == "explicit-close-three"
                and target.consuming_leaf is not None
            )
            or (
                target.cleanup_realization
                == "steal-value-plus-close-index-container"
                and target.consuming_leaf is not None
            )
            or target.logical_input_consumption != 3
            or target.logical_output_count != 0
            or target.success_stack_delta != -3
            or (
                target.cleanup_realization
                == "steal-value-plus-close-index-container"
                and not is_success_only_list_store
            )
            or (
                target.cleanup_realization
                != "steal-value-plus-close-index-container"
                and not has_error_unwind
            )
            or target.guard_deopt_count < 0
            or (
                target.guard_deopt_target is None
                and target.guard_deopt_count != 0
            )
            or (
                target.guard_deopt_target is not None
                and (
                    target.guard_deopt_count == 0
                    or not target.guard_deopt_before_action
                )
            )
            or target.success_dispatch != "DISPATCH"
            or target.semantic_sha256 != _digest(target.semantic_payload())
            or target.source_witness_sha256 != _digest(target.source_payload())
        ):
            raise GeneratedTier1IRError(
                "invalid generated STORE_SUBSCR target receipt"
            )
    semantic_payload = {
        "schema_version": ir.schema_version,
        "canonical_kind": ir.canonical_kind,
        "canonical_profile": ir.canonical_profile,
        "fast": ir.fast.semantic_payload(),
        "generic": ir.generic.semantic_payload(),
    }
    source_payload = {
        "schema_version": ir.schema_version,
        "fast": ir.fast.source_payload(),
        "generic": ir.generic.source_payload(),
    }
    if (
        ir.schema_version != GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION
        or ir.canonical_kind != GENERATED_STORE_SUBSCR_POSTLUDE_KIND
        or not ir.canonical_profile
        or ir.fast.cleanup_realization not in {
            "owned-two-plus-close-container",
            "steal-value-plus-close-index-container",
        }
        or ir.generic.cleanup_realization != "explicit-close-three"
        or ir.fast.guard_deopt_target != ir.generic.target
        or ir.fast.guard_deopt_count < 1
        or not ir.fast.guard_deopt_before_action
        or ir.generic.guard_deopt_target is not None
        or ir.generic.guard_deopt_count != 0
        or ir.semantic_sha256 != _digest(semantic_payload)
        or ir.source_witness_sha256 != _digest(source_payload)
    ):
        raise GeneratedTier1IRError(
            "invalid generated STORE_SUBSCR postlude receipt"
        )


def _binary_postlude_dialect_is_valid(
    canonical_kind: str,
    fast: GeneratedTier1TargetPostludeIR,
    generic: GeneratedTier1TargetPostludeIR,
) -> bool:
    """Recognize semantic cleanup/error dialects, not opcode spellings."""

    if canonical_kind == GENERATED_RETAINED_BINARY_POSTLUDE_KIND:
        return bool(
            fast.cleanup_realization == "post-action-consumes-two"
            and fast.error_label == "error"
            and fast.error_transfer == "interpreter-error-unwind"
            and generic.error_label == "error"
            and generic.error_transfer == "interpreter-error-unwind"
        )
    if (
        canonical_kind
        == GENERATED_SUCCESS_ONLY_RETAINED_BINARY_POSTLUDE_KIND
    ):
        return bool(
            fast.cleanup_realization == "post-action-consumes-two"
            and fast.error_label is None
            and fast.error_label_binding is None
            and fast.error_transfer == "no-action-error-transfer"
            and generic.error_label == "error"
            and generic.error_label_binding is not None
            and generic.error_transfer == "interpreter-error-unwind"
        )
    if (
        canonical_kind
        == GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND
    ):
        return bool(
            fast.cleanup_realization == "post-action-consumes-two"
            and fast.error_label is None
            and fast.error_label_binding is None
            and fast.error_transfer == "no-action-error-transfer"
            and generic.cleanup_realization == "action-consumes-two"
            and generic.error_label == "error"
            and generic.error_label_binding is not None
            and generic.error_transfer
            == "action-pop-two-before-interpreter-error-unwind"
        )
    if canonical_kind != GENERATED_CONSUMING_BINARY_POSTLUDE_KIND:
        return False

    deferred_error_pop = bool(
        fast.cleanup_realization in {
            "action-consumes-two",
            "action-helper-consumes-two",
        }
        and fast.error_label == "pop_2_error"
        and fast.error_transfer
        == "pop-two-then-interpreter-error-unwind"
        and generic.error_label == "error"
        and generic.error_transfer == "interpreter-error-unwind"
    )
    action_pop_before_error = bool(
        fast.cleanup_realization == "action-consumes-two"
        and generic.cleanup_realization == "action-consumes-two"
        and fast.error_label == "error"
        and generic.error_label == "error"
        and fast.error_transfer
        == "action-pop-two-before-interpreter-error-unwind"
        and generic.error_transfer
        == "action-pop-two-before-interpreter-error-unwind"
    )
    return deferred_error_pop or action_pop_before_error


def validate_generated_tier1_unary_postlude(
    ir: GeneratedTier1UnaryPostludeIR,
) -> None:
    """Validate hashes and guarded-unary generated-target invariants."""

    for target in (ir.fast, ir.generic):
        _validate_source_binding(target.target_binding)
        _validate_source_binding(target.action_binding)
        if target.error_label_binding is not None:
            _validate_source_binding(target.error_label_binding)
        for binding in target.stack_mutation_source_bindings:
            _validate_source_binding(binding)
        for binding in target.cleanup_call_source_bindings:
            _validate_source_binding(binding)
        for binding in target.cleanup_frame_sync_source_bindings:
            _validate_source_binding(binding)
        if target.stack_memory_control_binding is not None:
            _validate_source_binding(target.stack_memory_control_binding)
        expected_cleanup_count = (
            0
            if target.cleanup_realization in {
                "no-cleanup-input-preserved",
                "no-cleanup-guarded-immortal-singleton",
            }
            else 1
        )
        expected_store = {
            "preserve-input-slot": None,
            "store-result-in-current-slot": -1,
            "pop-push-result": 0,
        }.get(target.result_realization, "invalid")
        expected_memory_shape = {
            ("preserve-input-slot", ()): (
                "preserve-input-memory",
                0,
                False,
            ),
            ("store-result-in-current-slot", ()): (
                "overwrite-current-memory",
                1,
                False,
            ),
            ("store-result-in-current-slot", (-1, 1)): (
                "conditional-balanced-overwrite-memory",
                3,
                True,
            ),
            ("pop-push-result", (-1, 1)): (
                "pop-push-memory",
                3,
                False,
            ),
        }.get(
            (target.result_realization, target.source_stack_deltas),
            ("invalid", -1, False),
        )
        expected_memory_kind, expected_mutation_count, expects_control = (
            expected_memory_shape
        )
        frame_shape_valid = {
            "no-cleanup": (
                target.cleanup_call_count == 0
                and target.cleanup_frame_stack_offset is None
                and target.cleanup_frame_top_kind == "no-cleanup"
                and not target.cleanup_frame_sync_source_bindings
            ),
            "no-explicit-publish": (
                target.cleanup_call_count == 1
                and target.cleanup_frame_stack_offset is None
                and target.cleanup_frame_top_kind == "not-published-by-target"
                and not target.cleanup_frame_sync_source_bindings
            ),
            "spill-close-restore": (
                target.cleanup_call_count == 1
                and target.cleanup_frame_stack_offset in {-1, 0}
                and target.cleanup_frame_top_kind
                in {"input-excluded", "canonical-result-live"}
                and len(target.cleanup_frame_sync_source_bindings) == 2
            ),
            "publish-validate-close-invalidate": (
                target.cleanup_call_count == 1
                and target.cleanup_frame_stack_offset in {-1, 0}
                and target.cleanup_frame_top_kind
                in {"input-excluded", "canonical-result-live"}
                and len(target.cleanup_frame_sync_source_bindings) == 3
            ),
        }.get(target.cleanup_frame_sync_kind, False)
        if (
            target.action_binding_kind
            not in {"marked-generated-block", "whole-generated-target"}
            or target.cleanup_realization
            not in {
                "no-cleanup-input-preserved",
                "no-cleanup-guarded-immortal-singleton",
                "action-cleanup-call",
                "post-action-cleanup-call",
            }
            or target.cleanup_call_count != expected_cleanup_count
            or len(target.cleanup_call_symbols)
            != target.cleanup_call_count
            or len(target.cleanup_call_source_bindings)
            != target.cleanup_call_count
            or not frame_shape_valid
            or expected_store == "invalid"
            or target.result_store_offset != expected_store
            or sum(target.source_stack_deltas) != 0
            or target.stack_memory_realization != expected_memory_kind
            or len(target.stack_mutation_source_bindings)
            != expected_mutation_count
            or (target.stack_memory_control_binding is not None)
            != expects_control
            or target.success_stack_delta != 0
            or target.success_dispatch != "DISPATCH"
            or target.semantic_sha256 != _digest(target.semantic_payload())
            or target.source_witness_sha256 != _digest(target.source_payload())
        ):
            raise GeneratedTier1IRError(
                "invalid generated unary target postlude receipt"
            )
    semantic_payload = {
        "schema_version": ir.schema_version,
        "canonical_kind": ir.canonical_kind,
        "canonical_profile": ir.canonical_profile,
        "fast": ir.fast.semantic_payload(),
        "generic": ir.generic.semantic_payload(),
    }
    source_payload = {
        "schema_version": ir.schema_version,
        "fast": ir.fast.source_payload(),
        "generic": ir.generic.source_payload(),
    }
    if (
        ir.schema_version != GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION
        or ir.canonical_kind
        != GENERATED_GUARDED_UNARY_TRUTH_POSTLUDE_KIND
        or ir.fast.error_label is not None
        or ir.fast.error_label_binding is not None
        or ir.fast.error_transfer != "no-action-error-transfer"
        or ir.fast.guard_deopt_target != ir.generic.target
        or not ir.fast.guard_deopt_before_action
        or ir.generic.error_label != "error"
        or ir.generic.error_label_binding is None
        or ir.generic.error_transfer != "interpreter-error-unwind"
        or ir.generic.guard_deopt_target is not None
        or ir.generic.guard_deopt_before_action
        or ir.generic.cleanup_realization != "action-cleanup-call"
        or ir.generic.cleanup_call_count != 1
        or ir.generic.result_realization != "pop-push-result"
        or ir.generic.stack_memory_realization != "pop-push-memory"
        or ir.semantic_sha256 != _digest(semantic_payload)
        or ir.source_witness_sha256 != _digest(source_payload)
    ):
        raise GeneratedTier1IRError(
            "invalid generated guarded-unary postlude receipt"
        )


def _unique_match(pattern: re.Pattern[str], source: str, label: str) -> re.Match[str]:
    matches = tuple(pattern.finditer(source))
    if len(matches) != 1:
        raise GeneratedTier1IRError(
            f"generated {label} is missing or ambiguous ({len(matches)} matches)"
        )
    return matches[0]


def _block_binding(
    source: str,
    *,
    source_file: str,
    marker_start: int,
    open_brace: int,
) -> tuple[str, GeneratedSourceBinding, int]:
    end = _balanced_brace_end(source, open_brace)
    fragment = source[marker_start:end]
    return (
        fragment,
        GeneratedSourceBinding(
            source_file=source_file,
            start_line=_line_number(source, marker_start),
            end_line=_line_number(source, end - 1),
            start_offset=marker_start,
            end_offset=end,
            content_sha256=sha256(fragment.encode()).hexdigest(),
        ),
        end,
    )


def _span_binding(
    source: str,
    *,
    source_file: str,
    start: int,
    end: int,
) -> GeneratedSourceBinding:
    if start < 0 or end <= start or end > len(source):
        raise GeneratedTier1IRError("invalid generated source span")
    fragment = source[start:end]
    return GeneratedSourceBinding(
        source_file=source_file,
        start_line=_line_number(source, start),
        end_line=_line_number(source, end - 1),
        start_offset=start,
        end_offset=end,
        content_sha256=sha256(fragment.encode()).hexdigest(),
    )


def _target_fragment(
    source: str, target: str
) -> tuple[str, GeneratedSourceBinding, int, int]:
    pattern = re.compile(
        r"^[ \t]*TARGET\(\s*" + re.escape(target) + r"\s*\)\s*\{",
        re.MULTILINE,
    )
    match = _unique_match(pattern, source, f"TARGET({target})")
    open_brace = source.find("{", match.start(), match.end())
    fragment, binding, end = _block_binding(
        source,
        source_file=GENERATED_CASES_SOURCE_FILE,
        marker_start=match.start(),
        open_brace=open_brace,
    )
    return fragment, binding, match.start(), end


def _action_fragment(
    source: str,
    *,
    target_start: int,
    target_end: int,
    action_marker: str,
) -> tuple[str, GeneratedSourceBinding, int, int]:
    target_source = source[target_start:target_end]
    marker_pattern = re.compile(
        r"^[ \t]*//[ \t]*" + re.escape(action_marker) + r"[ \t]*$",
        re.MULTILINE,
    )
    marker = _unique_match(
        marker_pattern, target_source, f"action marker {action_marker}"
    )
    marker_start = target_start + marker.start()
    marker_end = target_start + marker.end()
    open_brace = source.find("{", marker_end, target_end)
    if open_brace < 0:
        raise GeneratedTier1IRError(
            f"generated action {action_marker} has no body"
        )
    fragment, binding, end = _block_binding(
        source,
        source_file=GENERATED_CASES_SOURCE_FILE,
        marker_start=marker_start,
        open_brace=open_brace,
    )
    return fragment, binding, marker_start, end


def _label_fragment(
    source: str, label: str
) -> tuple[str, GeneratedSourceBinding]:
    pattern = re.compile(
        r"^[ \t]*LABEL\(\s*" + re.escape(label) + r"\s*\)[ \t]*$",
        re.MULTILINE,
    )
    marker = _unique_match(pattern, source, f"LABEL({label})")
    open_brace = source.find("{", marker.end())
    if open_brace < 0:
        raise GeneratedTier1IRError(f"generated label {label} has no body")
    fragment, binding, _end = _block_binding(
        source,
        source_file=GENERATED_CASES_SOURCE_FILE,
        marker_start=marker.start(),
        open_brace=open_brace,
    )
    return fragment, binding


_CLOSE_CALL_PATTERN = re.compile(
    r"\b(?:PyStackRef_CLOSE_SPECIALIZED|PyStackRef_CLOSE|"
    r"PyStackRef_XCLOSE)\s*\("
)
_CLOSE_CALL_SYMBOL_PATTERN = re.compile(
    r"\b(?P<symbol>PyStackRef_CLOSE_SPECIALIZED|PyStackRef_CLOSE|"
    r"PyStackRef_XCLOSE)\s*\("
)
_CLEANUP_MARKER_PATTERN = re.compile(
    r"^[ \t]*//[ \t]*(?P<name>_POP_TOP(?:_[A-Za-z0-9_]+)?)"
    r"[ \t]*$",
    re.MULTILINE,
)


def _call_statement_span(
    source: str, match: re.Match[str]
) -> tuple[int, int]:
    """Return the exact ``callee(arguments);`` span selected by ``match``.

    The generated calls are usually simple, but their arguments are C
    expressions and may gain nested parentheses.  Balance the call instead
    of assuming that the next ``)`` terminates it.  Unknown comments,
    strings, or a missing semicolon fail closed.
    """

    opening = source.find("(", match.start(), match.end())
    if opening < 0:
        raise GeneratedTier1IRError("cleanup call has no opening parenthesis")
    depth = 0
    index = opening
    state = "code"
    closing = -1
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""
        if state == "line-comment":
            if char == "\n":
                state = "code"
        elif state == "block-comment":
            if char == "*" and next_char == "/":
                state = "code"
                index += 1
        elif state == "string":
            if char == "\\":
                index += 1
            elif char == '"':
                state = "code"
        elif state == "character":
            if char == "\\":
                index += 1
            elif char == "'":
                state = "code"
        else:
            if char == "/" and next_char == "/":
                state = "line-comment"
                index += 1
            elif char == "/" and next_char == "*":
                state = "block-comment"
                index += 1
            elif char == '"':
                state = "string"
            elif char == "'":
                state = "character"
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    closing = index
                    break
                if depth < 0:
                    break
        index += 1
    if closing < 0:
        raise GeneratedTier1IRError("unterminated cleanup call")
    semicolon = closing + 1
    while semicolon < len(source) and source[semicolon].isspace():
        semicolon += 1
    if semicolon >= len(source) or source[semicolon] != ";":
        raise GeneratedTier1IRError("cleanup call is not a C statement")
    return match.start(), semicolon + 1


def _extract_target_postlude(
    source: str,
    *,
    target: str,
    action_marker: str,
    consuming_helper: str | None = None,
    allow_no_action_error: bool = False,
) -> GeneratedTier1TargetPostludeIR:
    target_fragment, target_binding, target_start, target_end = _target_fragment(
        source, target
    )
    action_fragment, action_binding, _action_start, action_end = _action_fragment(
        source,
        target_start=target_start,
        target_end=target_end,
        action_marker=action_marker,
    )
    post_action = source[action_end:target_end]

    error_matches = tuple(re.finditer(
        r"\bJUMP_TO_LABEL\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        action_fragment,
    ))
    if len(error_matches) == 0 and allow_no_action_error:
        error_label = None
        error_label_fragment = ""
        error_label_binding = None
    elif error_matches and len({match.group(1) for match in error_matches}) == 1:
        # One action may contain several failure predicates that all transfer
        # to the same interpreter error continuation (for example pointer
        # failure followed by Boolean-normalization failure in COMPARE_OP).
        # They are one observable postlude edge, not an ambiguous choice.
        error_label = error_matches[0].group(1)
        error_label_fragment, error_label_binding = _label_fragment(
            source, error_label
        )
    else:
        raise GeneratedTier1IRError(
            f"{target} action error transfer is missing or ambiguous"
        )

    stores = tuple(re.finditer(
        r"\bstack_pointer\s*\[\s*(-?\d+)\s*\]\s*=\s*([^;]+);",
        target_fragment,
    ))
    delta_matches = tuple(re.finditer(
        r"\bstack_pointer\s*(\+=|-=)\s*(-?\d+)\s*;",
        target_fragment,
    ))
    deltas: list[int] = []
    for match in delta_matches:
        value = int(match.group(2))
        deltas.append(value if match.group(1) == "+=" else -value)
    action_stack_pop_before_error = False
    if deltas == [-1]:
        syntactic_result_offset = -2
    elif deltas == [-2, 1]:
        action_deltas = tuple(re.finditer(
            r"\bstack_pointer\s*(\+=|-=)\s*(-?\d+)\s*;",
            action_fragment,
        ))
        action_delta_values = tuple(
            int(match.group(2))
            if match.group(1) == "+="
            else -int(match.group(2))
            for match in action_deltas
        )
        if (
            action_delta_values != (-2,)
            or not error_matches
            or action_deltas[0].end() >= error_matches[0].start()
        ):
            raise GeneratedTier1IRError(
                f"{target} action stack pop does not precede its error edge"
            )
        action_stack_pop_before_error = True
        syntactic_result_offset = 0
    else:
        raise GeneratedTier1IRError(
            f"{target} success stack delta changed: {tuple(deltas)}"
        )

    result_stores = tuple(
        item
        for item in stores
        if int(item.group(1)) == syntactic_result_offset
    )
    if len(result_stores) != 1:
        raise GeneratedTier1IRError(
            f"{target} does not have one normalized result store at stack[-2]"
        )
    result_store = result_stores[0]
    if result_store.end() >= delta_matches[-1].start():
        raise GeneratedTier1IRError(
            f"{target} result store does not precede final stack commit"
        )

    action_close_matches = tuple(
        _CLOSE_CALL_SYMBOL_PATTERN.finditer(action_fragment)
    )
    action_close_symbols = tuple(
        match.group("symbol") for match in action_close_matches
    )
    post_action_close_symbols = tuple(
        match.group("symbol")
        for match in _CLOSE_CALL_SYMBOL_PATTERN.finditer(post_action)
    )
    action_closes = len(action_close_symbols)
    post_action_closes = len(post_action_close_symbols)
    cleanup_call_symbols = (
        action_close_symbols + post_action_close_symbols
    )
    cleanup_markers = tuple(
        match.group("name")
        for match in _CLEANUP_MARKER_PATTERN.finditer(post_action)
    )
    if action_closes == 2 and post_action_closes == 0:
        cleanup_realization = "action-consumes-two"
    elif action_closes == 0 and post_action_closes == 2:
        cleanup_realization = "post-action-consumes-two"
    elif (
        action_closes == 0
        and post_action_closes == 0
        and consuming_helper is not None
        and len(re.findall(
            r"\b" + re.escape(consuming_helper) + r"\s*\(",
            action_fragment,
        )) == 1
    ):
        cleanup_realization = "action-helper-consumes-two"
    else:
        raise GeneratedTier1IRError(
            f"{target} input cleanup is missing or mixed: "
            f"action={action_closes}, post-action={post_action_closes}"
        )
    if cleanup_realization == "post-action-consumes-two" and len(
        cleanup_markers
    ) != 2:
        raise GeneratedTier1IRError(
            f"{target} post-action cleanup markers changed"
        )
    if cleanup_realization in {
        "action-consumes-two", "action-helper-consumes-two"
    } and cleanup_markers:
        raise GeneratedTier1IRError(
            f"{target} unexpectedly has post-action cleanup markers"
        )
    if action_stack_pop_before_error and (
        cleanup_realization != "action-consumes-two"
        or not action_close_matches
        or action_close_matches[-1].end()
        >= next(re.finditer(
            r"\bstack_pointer\s*(?:\+=|-=)\s*-?2\s*;",
            action_fragment,
        )).start()
    ):
        raise GeneratedTier1IRError(
            f"{target} stack pop does not follow both input closes"
        )

    if len(re.findall(r"\bDISPATCH\s*\(\s*\)\s*;", post_action)) != 1:
        raise GeneratedTier1IRError(
            f"{target} success dispatch is missing or ambiguous"
        )
    if error_label is None:
        error_transfer = "no-action-error-transfer"
    elif error_label == "error":
        error_transfer = (
            "action-pop-two-before-interpreter-error-unwind"
            if action_stack_pop_before_error
            else "interpreter-error-unwind"
        )
    elif error_label == "pop_2_error":
        label_deltas = tuple(re.findall(
            r"\bstack_pointer\s*-=\s*2\s*;", error_label_fragment
        ))
        if len(label_deltas) != 1 or "JUMP_TO_LABEL(error)" not in (
            error_label_fragment.replace(" ", "")
        ):
            raise GeneratedTier1IRError(
                "pop_2_error no longer removes two entries before error"
            )
        error_transfer = "pop-two-then-interpreter-error-unwind"
    else:
        raise GeneratedTier1IRError(
            f"{target} uses unsupported error label {error_label}"
        )

    semantic_payload = {
        "target": target,
        "action_marker": action_marker,
        "error_label": error_label,
        "error_transfer": error_transfer,
        "cleanup_realization": cleanup_realization,
        "cleanup_call_count": action_closes + post_action_closes,
        "cleanup_call_symbols": cleanup_call_symbols,
        "cleanup_markers": cleanup_markers,
        "result_store_offset": -2,
        "result_store_expression": result_store.group(2).strip(),
        "success_stack_delta": -1,
        "success_dispatch": "DISPATCH",
    }
    source_payload = {
        "target_binding": asdict(target_binding),
        "action_binding": asdict(action_binding),
        "error_label_binding": (
            None
            if error_label_binding is None
            else asdict(error_label_binding)
        ),
    }
    return GeneratedTier1TargetPostludeIR(
        target=target,
        action_marker=action_marker,
        target_binding=target_binding,
        action_binding=action_binding,
        error_label=error_label,
        error_label_binding=error_label_binding,
        error_transfer=error_transfer,
        cleanup_realization=cleanup_realization,
        cleanup_call_count=action_closes + post_action_closes,
        cleanup_call_symbols=cleanup_call_symbols,
        cleanup_markers=cleanup_markers,
        result_store_offset=-2,
        result_store_expression=result_store.group(2).strip(),
        success_stack_delta=-1,
        success_dispatch="DISPATCH",
        semantic_sha256=_digest(semantic_payload),
        source_witness_sha256=_digest(source_payload),
    )


def _unary_action_fragment(
    source: str,
    *,
    target_fragment: str,
    target_binding: GeneratedSourceBinding,
    target_start: int,
    target_end: int,
    requested_marker: str | None,
    require_marker: bool,
) -> tuple[
    str, GeneratedSourceBinding, int, int, str | None, str
]:
    """Return a marked action block or the whole generated instruction.

    CPython emits a comment-delimited block for macro/uop members, but emits
    a single ``inst`` body without that comment in some revisions.  Falling
    back to the whole TARGET is therefore an explicit representation kind,
    not an unbound substring search.
    """

    marker_matches: tuple[re.Match[str], ...] = ()
    if requested_marker is not None:
        marker_matches = tuple(re.finditer(
            r"^[ \t]*//[ \t]*" + re.escape(requested_marker) + r"[ \t]*$",
            target_fragment,
            re.MULTILINE,
        ))
    if len(marker_matches) > 1:
        raise GeneratedTier1IRError(
            f"generated action marker {requested_marker} is ambiguous"
        )
    if len(marker_matches) == 1:
        fragment, binding, start, end = _action_fragment(
            source,
            target_start=target_start,
            target_end=target_end,
            action_marker=requested_marker or "",
        )
        return (
            fragment,
            binding,
            start,
            end,
            requested_marker,
            "marked-generated-block",
        )
    if require_marker:
        raise GeneratedTier1IRError(
            f"generated action marker {requested_marker} is missing"
        )
    return (
        target_fragment,
        target_binding,
        target_start,
        target_end,
        None,
        "whole-generated-target",
    )


def _extract_unary_target_postlude(
    source: str,
    *,
    target: str,
    action_marker: str | None,
    generic_target: str,
    is_generic: bool,
) -> GeneratedTier1UnaryTargetPostludeIR:
    target_fragment, target_binding, target_start, target_end = _target_fragment(
        source, target
    )
    (
        action_fragment,
        action_binding,
        action_start,
        action_end,
        realized_action_marker,
        action_binding_kind,
    ) = _unary_action_fragment(
        source,
        target_fragment=target_fragment,
        target_binding=target_binding,
        target_start=target_start,
        target_end=target_end,
        requested_marker=action_marker,
        require_marker=is_generic,
    )
    post_action = source[action_end:target_end]

    stores = tuple(re.finditer(
        r"\bstack_pointer\s*\[\s*(-?\d+)\s*\]\s*=\s*([^;]+);",
        target_fragment,
    ))
    if len(stores) > 1:
        raise GeneratedTier1IRError(
            f"{target} generated unary result store is ambiguous"
        )
    delta_matches = tuple(re.finditer(
        r"\bstack_pointer\s*(\+=|-=)\s*(-?\d+)\s*;",
        target_fragment,
    ))
    deltas: list[int] = []
    for match in delta_matches:
        value = int(match.group(2))
        deltas.append(value if match.group(1) == "+=" else -value)
    source_stack_deltas = tuple(deltas)

    if not stores:
        if source_stack_deltas:
            raise GeneratedTier1IRError(
                f"{target} changes the unary stack without storing a result"
            )
        result_realization = "preserve-input-slot"
        result_store_offset = None
        result_store_expression = "preserved-input"
    else:
        store = stores[0]
        result_store_offset = int(store.group(1))
        expression = store.group(2).strip()
        if expression == "res":
            result_store_expression = "res"
        elif expression == "value" and re.search(
            r"\bvalue\s*=\s*res\s*;", target_fragment[: store.start()]
        ):
            result_store_expression = "value-alias-of-res"
        else:
            raise GeneratedTier1IRError(
                f"{target} generated result store no longer uses action result"
            )
        if result_store_offset == -1 and source_stack_deltas in {
            (), (-1, 1)
        }:
            result_realization = "store-result-in-current-slot"
        elif result_store_offset == 0 and source_stack_deltas == (-1, 1):
            result_realization = "pop-push-result"
        else:
            raise GeneratedTier1IRError(
                f"{target} generated unary stack realization changed"
            )

    ordered_mutations = sorted(
        tuple((match.start(), match.end()) for match in stores)
        + tuple((match.start(), match.end()) for match in delta_matches)
    )
    stack_mutation_source_bindings = tuple(
        _span_binding(
            source,
            source_file=GENERATED_CASES_SOURCE_FILE,
            start=target_start + start,
            end=target_start + end,
        )
        for start, end in ordered_mutations
    )
    stack_memory_control_binding = None
    if result_realization == "preserve-input-slot":
        stack_memory_realization = "preserve-input-memory"
    elif (
        result_realization == "store-result-in-current-slot"
        and not source_stack_deltas
    ):
        stack_memory_realization = "overwrite-current-memory"
    elif (
        result_realization == "store-result-in-current-slot"
        and source_stack_deltas == (-1, 1)
    ):
        if len(delta_matches) != 2:
            raise GeneratedTier1IRError(
                f"{target} conditional stack balance is ambiguous"
            )
        first_delta = target_start + delta_matches[0].start()
        last_delta_end = target_start + delta_matches[-1].end()
        enclosing_candidates: list[tuple[int, int]] = []
        for brace in re.finditer(r"\{", source[target_start:first_delta]):
            open_offset = target_start + brace.start()
            try:
                close_offset = _balanced_brace_end(source, open_offset)
            except GeneratedTier1IRError:
                continue
            if close_offset >= last_delta_end:
                enclosing_candidates.append((open_offset, close_offset))
        if not enclosing_candidates:
            raise GeneratedTier1IRError(
                f"{target} conditional stack balance has no source block"
            )
        open_offset, close_offset = max(enclosing_candidates)
        prefix_start = max(target_start, open_offset - 80)
        prefix = source[prefix_start:open_offset]
        else_match = re.search(r"\belse\s*$", prefix)
        branch = source[open_offset:close_offset]
        if (
            else_match is None
            or len(re.findall(
                r"\bres\s*=\s*PyStackRef_True\s*;", branch
            ))
            != 1
            or not all(
                open_offset <= target_start + match.start()
                and target_start + match.end() <= close_offset
                for match in delta_matches
            )
        ):
            raise GeneratedTier1IRError(
                f"{target} conditional stack balance is not true-selected"
            )
        control_start = prefix_start + else_match.start()
        stack_memory_control_binding = _span_binding(
            source,
            source_file=GENERATED_CASES_SOURCE_FILE,
            start=control_start,
            end=close_offset,
        )
        stack_memory_realization = (
            "conditional-balanced-overwrite-memory"
        )
    elif result_realization == "pop-push-result":
        stack_memory_realization = "pop-push-memory"
    else:
        raise GeneratedTier1IRError(
            f"{target} has no guarded-unary stack memory lowering"
        )

    action_close_symbols = tuple(
        match.group("symbol")
        for match in _CLOSE_CALL_SYMBOL_PATTERN.finditer(action_fragment)
    )
    post_action_close_symbols = tuple(
        match.group("symbol")
        for match in _CLOSE_CALL_SYMBOL_PATTERN.finditer(post_action)
    )
    action_closes = len(action_close_symbols)
    post_action_closes = len(post_action_close_symbols)
    cleanup_call_symbols = (
        action_close_symbols + post_action_close_symbols
    )
    target_close_matches = tuple(
        _CLOSE_CALL_SYMBOL_PATTERN.finditer(target_fragment)
    )
    if tuple(
        match.group("symbol") for match in target_close_matches
    ) != cleanup_call_symbols:
        raise GeneratedTier1IRError(
            f"{target} cleanup call ordering is not source-bound"
        )
    cleanup_call_source_bindings = tuple(
        _span_binding(
            source,
            source_file=GENERATED_CASES_SOURCE_FILE,
            start=target_start + call_start,
            end=target_start + call_end,
        )
        for call_start, call_end in (
            _call_statement_span(target_fragment, match)
            for match in target_close_matches
        )
    )
    cleanup_markers = tuple(
        match.group("name")
        for match in _CLEANUP_MARKER_PATTERN.finditer(target_fragment)
    )
    if action_closes == 0 and post_action_closes == 0:
        if result_realization == "preserve-input-slot":
            cleanup_realization = "no-cleanup-input-preserved"
        elif (
            len(re.findall(r"\bPyStackRef_IsNone\s*\(", target_fragment))
            == 1
            and len(re.findall(
                r"\bres\s*=\s*PyStackRef_False\s*;", target_fragment
            ))
            == 1
        ):
            cleanup_realization = (
                "no-cleanup-guarded-immortal-singleton"
            )
        else:
            raise GeneratedTier1IRError(
                f"{target} generated unary cleanup call is missing"
            )
    elif action_closes == 1 and post_action_closes == 0:
        cleanup_realization = "action-cleanup-call"
    elif action_closes == 0 and post_action_closes == 1:
        cleanup_realization = "post-action-cleanup-call"
    else:
        raise GeneratedTier1IRError(
            f"{target} generated unary cleanup is missing or mixed: "
            f"action={action_closes}, post-action={post_action_closes}"
        )
    if (
        cleanup_realization == "post-action-cleanup-call"
        and len(cleanup_markers) != 1
    ):
        raise GeneratedTier1IRError(
            f"{target} post-action unary cleanup marker changed"
        )
    if (
        cleanup_realization in {
            "no-cleanup-input-preserved",
            "no-cleanup-guarded-immortal-singleton",
        }
        and result_realization == "pop-push-result"
    ):
        raise GeneratedTier1IRError(
            f"{target} pop/push unary path lost its cleanup call"
        )

    cleanup_frame_sync_source_bindings: tuple[
        GeneratedSourceBinding, ...
    ] = ()
    if not cleanup_call_symbols:
        cleanup_frame_sync_kind = "no-cleanup"
        cleanup_frame_stack_offset = None
        cleanup_frame_top_kind = "no-cleanup"
    else:
        close_matches = target_close_matches
        if len(close_matches) != 1:
            raise GeneratedTier1IRError(
                f"{target} cleanup/frame synchronization is ambiguous"
            )
        close_match = close_matches[0]
        set_matches = tuple(re.finditer(
            r"\b_PyFrame_SetStackPointer\s*\(\s*frame\s*,\s*"
            r"stack_pointer\s*\)\s*;",
            target_fragment,
        ))
        preceding_sets = tuple(
            match for match in set_matches
            if match.end() <= close_match.start()
        )
        if not preceding_sets:
            cleanup_frame_sync_kind = "no-explicit-publish"
            cleanup_frame_stack_offset = None
            cleanup_frame_top_kind = "not-published-by-target"
        else:
            set_match = preceding_sets[-1]
            validate_matches = tuple(re.finditer(
                r"\b_PyFrame_StackPointerValidate\s*\(\s*frame\s*\)\s*;",
                target_fragment[set_match.end():close_match.start()],
            ))
            get_matches = tuple(re.finditer(
                r"\bstack_pointer\s*=\s*"
                r"_PyFrame_GetStackPointer\s*\(\s*frame\s*\)\s*;",
                target_fragment[close_match.end():],
            ))
            invalidate_matches = tuple(re.finditer(
                r"\b_PyFrame_StackPointerInvalidate\s*\(\s*frame\s*\)\s*;",
                target_fragment[close_match.end():],
            ))
            if (
                not validate_matches
                and len(get_matches) == 1
                and not invalidate_matches
            ):
                terminal_match = get_matches[0]
                terminal_start = close_match.end() + terminal_match.start()
                terminal_end = close_match.end() + terminal_match.end()
                cleanup_frame_sync_kind = "spill-close-restore"
                sync_spans = (
                    (set_match.start(), set_match.end()),
                    (terminal_start, terminal_end),
                )
            elif (
                len(validate_matches) == 1
                and not get_matches
                and len(invalidate_matches) == 1
            ):
                validate_match = validate_matches[0]
                validate_start = set_match.end() + validate_match.start()
                validate_end = set_match.end() + validate_match.end()
                terminal_match = invalidate_matches[0]
                terminal_start = close_match.end() + terminal_match.start()
                terminal_end = close_match.end() + terminal_match.end()
                cleanup_frame_sync_kind = (
                    "publish-validate-close-invalidate"
                )
                sync_spans = (
                    (set_match.start(), set_match.end()),
                    (validate_start, validate_end),
                    (terminal_start, terminal_end),
                )
            else:
                raise GeneratedTier1IRError(
                    f"{target} cleanup/frame synchronization changed"
                )
            cleanup_frame_stack_offset = sum(
                delta
                for delta, match in zip(
                    source_stack_deltas, delta_matches, strict=True
                )
                if match.end() <= set_match.start()
            )
            result_live = any(
                store.end() <= close_match.start() for store in stores
            )
            if cleanup_frame_stack_offset == -1 and not result_live:
                cleanup_frame_top_kind = "input-excluded"
            elif cleanup_frame_stack_offset == 0 and result_live:
                cleanup_frame_top_kind = "canonical-result-live"
            else:
                raise GeneratedTier1IRError(
                    f"{target} published cleanup stack shape changed"
                )
            cleanup_frame_sync_source_bindings = tuple(
                _span_binding(
                    source,
                    source_file=GENERATED_CASES_SOURCE_FILE,
                    start=target_start + start,
                    end=target_start + end,
                )
                for start, end in sync_spans
            )

    error_matches = tuple(re.finditer(
        r"\bJUMP_TO_LABEL\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        action_fragment,
    ))
    if is_generic:
        if len(error_matches) != 1 or error_matches[0].group(1) != "error":
            raise GeneratedTier1IRError(
                f"{target} generic unary error transfer changed"
            )
        error_label: str | None = "error"
        _error_fragment, error_label_binding = _label_fragment(source, "error")
        error_transfer = "interpreter-error-unwind"
    else:
        all_error_matches = tuple(re.finditer(
            r"\bJUMP_TO_LABEL\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
            target_fragment,
        ))
        if all_error_matches:
            raise GeneratedTier1IRError(
                f"{target} fast unary action gained an error transfer"
            )
        error_label = None
        error_label_binding = None
        error_transfer = "no-action-error-transfer"

    predicted = tuple(re.finditer(
        r"\bJUMP_TO_PREDICTED\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        target_fragment,
    ))
    if is_generic:
        if predicted:
            raise GeneratedTier1IRError(
                f"{target} generic unary action unexpectedly deopts"
            )
        guard_deopt_target = None
        guard_deopt_before_action = False
    else:
        if len(predicted) != 1 or predicted[0].group(1) != generic_target:
            raise GeneratedTier1IRError(
                f"{target} generated guard no longer deopts to {generic_target}"
            )
        if action_binding_kind == "marked-generated-block":
            observable_action_start = action_start - target_start
        else:
            action_effects = tuple(re.finditer(
                r"\bSTAT_INC\(\s*TO_BOOL\s*,\s*hit\s*\)\s*;",
                target_fragment,
            ))
            if len(action_effects) != 1:
                raise GeneratedTier1IRError(
                    f"{target} whole-target unary action boundary is ambiguous"
                )
            observable_action_start = action_effects[0].start()
        guard_deopt_before_action = predicted[0].end() < observable_action_start
        if not guard_deopt_before_action:
            raise GeneratedTier1IRError(
                f"{target} generated deopt moved after the unary action"
            )
        guard_deopt_target = generic_target

    if len(re.findall(r"\bDISPATCH\s*\(\s*\)\s*;", target_fragment)) != 1:
        raise GeneratedTier1IRError(
            f"{target} unary success dispatch is missing or ambiguous"
        )

    semantic_payload = {
        "target": target,
        "action_marker": realized_action_marker,
        "action_binding_kind": action_binding_kind,
        "error_label": error_label,
        "error_transfer": error_transfer,
        "cleanup_realization": cleanup_realization,
        "cleanup_call_count": action_closes + post_action_closes,
        "cleanup_call_symbols": cleanup_call_symbols,
        "cleanup_markers": cleanup_markers,
        "cleanup_frame_sync_kind": cleanup_frame_sync_kind,
        "cleanup_frame_stack_offset": cleanup_frame_stack_offset,
        "cleanup_frame_top_kind": cleanup_frame_top_kind,
        "result_realization": result_realization,
        "result_store_offset": result_store_offset,
        "result_store_expression": result_store_expression,
        "source_stack_deltas": source_stack_deltas,
        "stack_memory_realization": stack_memory_realization,
        "success_stack_delta": 0,
        "guard_deopt_target": guard_deopt_target,
        "guard_deopt_before_action": guard_deopt_before_action,
        "success_dispatch": "DISPATCH",
    }
    source_payload = {
        "target_binding": asdict(target_binding),
        "action_binding": asdict(action_binding),
        "cleanup_call_source_bindings": tuple(
            asdict(binding) for binding in cleanup_call_source_bindings
        ),
        "cleanup_frame_sync_source_bindings": tuple(
            asdict(binding)
            for binding in cleanup_frame_sync_source_bindings
        ),
        "stack_mutation_source_bindings": tuple(
            asdict(binding) for binding in stack_mutation_source_bindings
        ),
        "stack_memory_control_binding": (
            None
            if stack_memory_control_binding is None
            else asdict(stack_memory_control_binding)
        ),
        "error_label_binding": (
            None
            if error_label_binding is None
            else asdict(error_label_binding)
        ),
    }
    return GeneratedTier1UnaryTargetPostludeIR(
        target=target,
        action_marker=realized_action_marker,
        action_binding_kind=action_binding_kind,
        target_binding=target_binding,
        action_binding=action_binding,
        error_label=error_label,
        error_label_binding=error_label_binding,
        error_transfer=error_transfer,
        cleanup_realization=cleanup_realization,
        cleanup_call_count=action_closes + post_action_closes,
        cleanup_call_symbols=cleanup_call_symbols,
        cleanup_call_source_bindings=cleanup_call_source_bindings,
        cleanup_markers=cleanup_markers,
        cleanup_frame_sync_kind=cleanup_frame_sync_kind,
        cleanup_frame_stack_offset=cleanup_frame_stack_offset,
        cleanup_frame_top_kind=cleanup_frame_top_kind,
        cleanup_frame_sync_source_bindings=(
            cleanup_frame_sync_source_bindings
        ),
        result_realization=result_realization,
        result_store_offset=result_store_offset,
        result_store_expression=result_store_expression,
        source_stack_deltas=source_stack_deltas,
        stack_memory_realization=stack_memory_realization,
        stack_mutation_source_bindings=stack_mutation_source_bindings,
        stack_memory_control_binding=stack_memory_control_binding,
        success_stack_delta=0,
        guard_deopt_target=guard_deopt_target,
        guard_deopt_before_action=guard_deopt_before_action,
        success_dispatch="DISPATCH",
        semantic_sha256=_digest(semantic_payload),
        source_witness_sha256=_digest(source_payload),
    )


def extract_generated_tier1_binary_postlude(
    *,
    cpython_root: Path,
    fast_target: str,
    generic_target: str,
    fast_action_marker: str,
    generic_action_marker: str,
    canonical_kind: str,
    canonical_profile: str,
    fast_consuming_helper: str | None = None,
) -> GeneratedTier1BinaryPostludeIR:
    """Extract the generated binary success/error observation fail-closed."""

    generated_path = cpython_root.resolve() / GENERATED_CASES_SOURCE_FILE
    if not generated_path.is_file():
        raise GeneratedTier1IRError(
            f"generated Tier-1 source is missing: {generated_path}"
        )
    source = generated_path.read_text()
    fast = _extract_target_postlude(
        source,
        target=fast_target,
        action_marker=fast_action_marker,
        consuming_helper=fast_consuming_helper,
        allow_no_action_error=(
            canonical_kind in {
                GENERATED_SUCCESS_ONLY_RETAINED_BINARY_POSTLUDE_KIND,
                GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND,
            }
        ),
    )
    generic = _extract_target_postlude(
        source, target=generic_target, action_marker=generic_action_marker
    )

    if not _binary_postlude_dialect_is_valid(
        canonical_kind, fast, generic
    ):
        raise GeneratedTier1IRError(
            f"unsupported generated binary postlude profile {canonical_profile}"
        )
    if (
        fast.result_store_offset != generic.result_store_offset
        or fast.success_stack_delta != generic.success_stack_delta
        or generic.cleanup_call_count != 2
        or fast.cleanup_call_count
        != (0 if fast.cleanup_realization == "action-helper-consumes-two" else 2)
    ):
        raise GeneratedTier1IRError(
            "generated fast/generic postlude does not realize the canonical "
            "binary observation"
        )

    semantic_payload = {
        "schema_version": GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        "canonical_kind": canonical_kind,
        "canonical_profile": canonical_profile,
        "fast": fast.semantic_payload(),
        "generic": generic.semantic_payload(),
    }
    source_payload = {
        "schema_version": GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        "fast": fast.source_payload(),
        "generic": generic.source_payload(),
    }
    ir = GeneratedTier1BinaryPostludeIR(
        schema_version=GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        canonical_kind=canonical_kind,
        canonical_profile=canonical_profile,
        fast=fast,
        generic=generic,
        semantic_sha256=_digest(semantic_payload),
        source_witness_sha256=_digest(source_payload),
    )
    validate_generated_tier1_binary_postlude(ir)
    return ir


def _signed_stack_deltas(fragment: str) -> tuple[int, ...]:
    matches = tuple(re.finditer(
        r"\bstack_pointer\s*(\+=|-=)\s*(-?\d+)\s*;", fragment
    ))
    return tuple(
        int(match.group(2))
        if match.group(1) == "+="
        else -int(match.group(2))
        for match in matches
    )


def _extract_store_subscr_target(
    source: str,
    *,
    target: str,
    action_marker: str,
    consuming_leaf: str | None,
    cleanup_realization: str,
    guard_deopt_target: str | None,
) -> GeneratedTier1StoreSubscrTargetIR:
    target_fragment, target_binding, target_start, target_end = (
        _target_fragment(source, target)
    )
    action_fragment, action_binding, _action_start, action_end = (
        _action_fragment(
            source,
            target_start=target_start,
            target_end=target_end,
            action_marker=action_marker,
        )
    )
    post_action = source[action_end:target_end]
    error_jumps = tuple(re.finditer(
        r"\bJUMP_TO_LABEL\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        action_fragment,
    ))
    action_deltas = _signed_stack_deltas(action_fragment)
    post_deltas = _signed_stack_deltas(post_action)
    target_deltas = _signed_stack_deltas(target_fragment)
    action_closes = tuple(
        match.group("symbol")
        for match in _CLOSE_CALL_SYMBOL_PATTERN.finditer(action_fragment)
    )
    post_closes = tuple(
        match.group("symbol")
        for match in _CLOSE_CALL_SYMBOL_PATTERN.finditer(post_action)
    )
    err_conditions = tuple(re.finditer(
        r"\bif\s*\(\s*err\s*\)", action_fragment
    ))
    error_binding: GeneratedSourceBinding | None
    error_stack_delta: int | None
    error_transfer: str

    if cleanup_realization == "owned-two-plus-close-container":
        if consuming_leaf is None:
            raise GeneratedTier1IRError(
                f"{target} owned-input leaf is missing"
            )
        leaf_calls = tuple(re.finditer(
            r"\b" + re.escape(consuming_leaf) + r"\s*\(",
            action_fragment,
        ))
        if (
            len(leaf_calls) != 1
            or len(error_jumps) != 1
            or error_jumps[0].group(1) != "error"
            or len(err_conditions) != 1
            or action_deltas != (-3,)
            or post_deltas != (-3,)
            or target_deltas != (-3, -3)
            or len(action_closes) != 1
            or len(post_closes) != 1
            or err_conditions[0].start()
            >= next(re.finditer(
                r"\bstack_pointer\s*(?:\+=|-=)\s*-?3\s*;",
                action_fragment,
            )).start()
            or re.search(r"\bst\s*=\s*dict_st\s*;", action_fragment)
            is None
        ):
            raise GeneratedTier1IRError(
                f"{target} owned-input item-store postlude changed"
            )
        _error_fragment, error_binding = _label_fragment(source, "error")
        error_stack_delta = -3
        error_transfer = "interpreter-error-unwind"
        observable_action_pattern = (
            r"\b" + re.escape(consuming_leaf) + r"\s*\("
        )
    elif cleanup_realization == "explicit-close-three":
        if consuming_leaf is not None:
            raise GeneratedTier1IRError(
                f"{target} explicit cleanup unexpectedly consumes a leaf"
            )
        delta_match = tuple(re.finditer(
            r"\bstack_pointer\s*(?:\+=|-=)\s*-?3\s*;",
            action_fragment,
        ))
        if (
            action_deltas != (-3,)
            or post_deltas
            or target_deltas != (-3,)
            or len(action_closes) != 3
            or post_closes
            or len(error_jumps) != 1
            or error_jumps[0].group(1) != "error"
            or len(err_conditions) != 1
            or len(delta_match) != 1
            or delta_match[0].end() >= err_conditions[0].start()
        ):
            raise GeneratedTier1IRError(
                f"{target} explicit-cleanup item-store postlude changed"
            )
        _error_fragment, error_binding = _label_fragment(source, "error")
        error_stack_delta = -3
        error_transfer = "interpreter-error-unwind"
        observable_action_pattern = r"\bPyObject_SetItem\s*\("
    elif cleanup_realization == "steal-value-plus-close-index-container":
        store_calls = tuple(re.finditer(
            r"\bFT_ATOMIC_STORE_PTR_RELEASE\s*\(\s*"
            r"_PyList_ITEMS\s*\(\s*list\s*\)\s*\[\s*index\s*\]\s*,"
            r"\s*PyStackRef_AsPyObjectSteal\s*\(\s*value\s*\)\s*\)",
            action_fragment,
        ))
        old_value_releases = tuple(re.finditer(
            r"\bPy_DECREF\s*\(\s*old_value\s*\)\s*;",
            action_fragment,
        ))
        if (
            consuming_leaf is not None
            or len(store_calls) != 1
            or len(old_value_releases) != 1
            or error_jumps
            or err_conditions
            or action_deltas != (-1,)
            or post_deltas != (-2,)
            or target_deltas != (-1, -2)
            or action_closes
            or len(post_closes) != 2
            or tuple(post_closes)
            != ("PyStackRef_CLOSE_SPECIALIZED", "PyStackRef_XCLOSE")
            or store_calls[0].start() >= old_value_releases[0].start()
        ):
            raise GeneratedTier1IRError(
                f"{target} direct-list item-store postlude changed"
            )
        error_binding = None
        error_stack_delta = None
        error_transfer = "none-success-only"
        observable_action_pattern = (
            r"\bFT_ATOMIC_STORE_PTR_RELEASE\s*\("
        )
    else:
        raise GeneratedTier1IRError(
            f"{target} has an unsupported item-store cleanup realization"
        )

    predicted = tuple(re.finditer(
        r"\bJUMP_TO_PREDICTED\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        target_fragment,
    ))
    observable_action = tuple(re.finditer(
        observable_action_pattern, target_fragment
    ))
    if len(observable_action) != 1:
        raise GeneratedTier1IRError(
            f"{target} observable item-store action is ambiguous"
        )
    observable_offset = observable_action[0].start()
    if guard_deopt_target is None:
        if predicted:
            raise GeneratedTier1IRError(
                f"{target} unexpectedly contains a predicted deopt"
            )
        guard_deopt_count = 0
        guard_deopt_before_action = True
    else:
        before_action = target_fragment[:observable_offset]
        if (
            not predicted
            or any(match.group(1) != guard_deopt_target for match in predicted)
            or any(match.start() >= observable_offset for match in predicted)
            or _signed_stack_deltas(before_action)
            or _CLOSE_CALL_SYMBOL_PATTERN.search(before_action) is not None
        ):
            raise GeneratedTier1IRError(
                f"{target} deopt no longer precedes observable mutation"
            )
        guard_deopt_count = len(predicted)
        guard_deopt_before_action = True

    if len(re.findall(r"\bDISPATCH\s*\(\s*\)\s*;", post_action)) != 1:
        raise GeneratedTier1IRError(
            f"{target} item-store success dispatch changed"
        )
    semantic_payload = {
        "target": target,
        "action_marker": action_marker,
        "cleanup_realization": cleanup_realization,
        "cleanup_call_symbols": action_closes + post_closes,
        "consuming_leaf": consuming_leaf,
        "logical_input_consumption": 3,
        "logical_output_count": 0,
        "success_stack_delta": -3,
        "error_stack_delta": error_stack_delta,
        "error_transfer": error_transfer,
        "guard_deopt_target": guard_deopt_target,
        "guard_deopt_count": guard_deopt_count,
        "guard_deopt_before_action": guard_deopt_before_action,
        "success_dispatch": "DISPATCH",
    }
    source_payload = {
        "target_binding": asdict(target_binding),
        "action_binding": asdict(action_binding),
        "error_label_binding": (
            None if error_binding is None else asdict(error_binding)
        ),
    }
    return GeneratedTier1StoreSubscrTargetIR(
        target=target,
        action_marker=action_marker,
        target_binding=target_binding,
        action_binding=action_binding,
        error_label_binding=error_binding,
        cleanup_realization=cleanup_realization,
        cleanup_call_symbols=action_closes + post_closes,
        consuming_leaf=consuming_leaf,
        logical_input_consumption=3,
        logical_output_count=0,
        success_stack_delta=-3,
        error_stack_delta=error_stack_delta,
        error_transfer=error_transfer,
        guard_deopt_target=guard_deopt_target,
        guard_deopt_count=guard_deopt_count,
        guard_deopt_before_action=guard_deopt_before_action,
        success_dispatch="DISPATCH",
        semantic_sha256=_digest(semantic_payload),
        source_witness_sha256=_digest(source_payload),
    )


def extract_generated_tier1_store_subscr_postlude(
    *,
    cpython_root: Path,
    fast_target: str,
    generic_target: str,
    fast_action_marker: str,
    generic_action_marker: str,
    consuming_leaf: str | None,
    canonical_profile: str,
    fast_cleanup_realization: str = "owned-two-plus-close-container",
) -> GeneratedTier1StoreSubscrPostludeIR:
    """Extract the common 3-input/0-output success and error suffix."""

    generated_path = cpython_root.resolve() / GENERATED_CASES_SOURCE_FILE
    if not generated_path.is_file():
        raise GeneratedTier1IRError(
            f"generated Tier-1 source is missing: {generated_path}"
        )
    source = generated_path.read_text()
    fast = _extract_store_subscr_target(
        source,
        target=fast_target,
        action_marker=fast_action_marker,
        consuming_leaf=consuming_leaf,
        cleanup_realization=fast_cleanup_realization,
        guard_deopt_target=generic_target,
    )
    generic = _extract_store_subscr_target(
        source,
        target=generic_target,
        action_marker=generic_action_marker,
        consuming_leaf=None,
        cleanup_realization="explicit-close-three",
        guard_deopt_target=None,
    )
    semantic_payload = {
        "schema_version": GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        "canonical_kind": GENERATED_STORE_SUBSCR_POSTLUDE_KIND,
        "canonical_profile": canonical_profile,
        "fast": fast.semantic_payload(),
        "generic": generic.semantic_payload(),
    }
    source_payload = {
        "schema_version": GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        "fast": fast.source_payload(),
        "generic": generic.source_payload(),
    }
    ir = GeneratedTier1StoreSubscrPostludeIR(
        schema_version=GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        canonical_kind=GENERATED_STORE_SUBSCR_POSTLUDE_KIND,
        canonical_profile=canonical_profile,
        fast=fast,
        generic=generic,
        semantic_sha256=_digest(semantic_payload),
        source_witness_sha256=_digest(source_payload),
    )
    validate_generated_tier1_store_subscr_postlude(ir)
    return ir


def extract_generated_tier1_unary_postlude(
    *,
    cpython_root: Path,
    fast_target: str,
    generic_target: str,
    fast_action_marker: str | None,
    generic_action_marker: str,
    canonical_profile: str,
) -> GeneratedTier1UnaryPostludeIR:
    """Extract a guarded unary 1-to-1 observation from generated C.

    Only the selected generic TARGET's unary action is inspected.  Generic
    behavior outside the fast guard is intentionally not parsed.
    """

    generated_path = cpython_root.resolve() / GENERATED_CASES_SOURCE_FILE
    if not generated_path.is_file():
        raise GeneratedTier1IRError(
            f"generated Tier-1 source is missing: {generated_path}"
        )
    source = generated_path.read_text()
    fast = _extract_unary_target_postlude(
        source,
        target=fast_target,
        action_marker=fast_action_marker,
        generic_target=generic_target,
        is_generic=False,
    )
    generic = _extract_unary_target_postlude(
        source,
        target=generic_target,
        action_marker=generic_action_marker,
        generic_target=generic_target,
        is_generic=True,
    )
    semantic_payload = {
        "schema_version": GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        "canonical_kind": GENERATED_GUARDED_UNARY_TRUTH_POSTLUDE_KIND,
        "canonical_profile": canonical_profile,
        "fast": fast.semantic_payload(),
        "generic": generic.semantic_payload(),
    }
    source_payload = {
        "schema_version": GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        "fast": fast.source_payload(),
        "generic": generic.source_payload(),
    }
    ir = GeneratedTier1UnaryPostludeIR(
        schema_version=GENERATED_TIER1_POSTLUDE_IR_SCHEMA_VERSION,
        canonical_kind=GENERATED_GUARDED_UNARY_TRUTH_POSTLUDE_KIND,
        canonical_profile=canonical_profile,
        fast=fast,
        generic=generic,
        semantic_sha256=_digest(semantic_payload),
        source_witness_sha256=_digest(source_payload),
    )
    validate_generated_tier1_unary_postlude(ir)
    return ir
