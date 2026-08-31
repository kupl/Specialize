"""Fail-closed consistency checks between redundant RuleIR projections.

The extractor deliberately records both source-member witnesses and convenient
guard/action/runtime projections.  A later matcher must not accept a rule when
only one projection has been changed: doing so would let semantic recognition
silently ignore source drift.  These checks are family- and renderer-neutral.
"""

from __future__ import annotations

import hashlib
import re

from ..extractor import (
    ExtractionError,
    _classify_exit,
    _classify_runtime_effect,
    _exit_conditions,
    _first_macro_argument,
    _runtime_effect_calls,
)
from ..ir import SpecializationRule, UopPart


_MACRO_MARKER = re.compile(r"/\*\s+[^*]+?\s+\*/")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _macro_body_fragments(body: str) -> tuple[str, ...] | None:
    markers = tuple(_MACRO_MARKER.finditer(body))
    if not markers or body[: markers[0].start()].strip():
        return None
    fragments: list[str] = []
    for index, marker in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else len(body)
        fragment = body[marker.end() : end].strip()
        if not fragment:
            return None
        fragments.append(fragment)
    return tuple(fragments)


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_C_RESERVED = frozenset(
    {
        "NULL",
        "alignas",
        "alignof",
        "auto",
        "bool",
        "break",
        "case",
        "char",
        "const",
        "continue",
        "default",
        "do",
        "double",
        "else",
        "enum",
        "extern",
        "false",
        "float",
        "for",
        "goto",
        "if",
        "inline",
        "int",
        "long",
        "register",
        "restrict",
        "return",
        "short",
        "signed",
        "sizeof",
        "static",
        "struct",
        "switch",
        "thread_local",
        "true",
        "typedef",
        "typeof",
        "typeof_unqual",
        "union",
        "unsigned",
        "void",
        "volatile",
        "while",
        "_Atomic",
        "_BitInt",
        "_Bool",
        "_Complex",
        "_Decimal128",
        "_Decimal32",
        "_Decimal64",
        "_Generic",
        "_Imaginary",
        "_Noreturn",
        "_Static_assert",
        "_Thread_local",
    }
)


def _is_local_identifier(tokens: tuple[str, ...], index: int) -> bool:
    """Conservatively identify an alpha-renamable C local.

    Calls/macros, fields, CPython globals/types, and uppercase constants remain
    literal source evidence.  Lower-case locals may change spelling provided
    the renaming is a consistent bijection over the complete fragment.
    """

    token = tokens[index]
    if _IDENTIFIER.fullmatch(token) is None or token in _C_RESERVED:
        return False
    if not token[0].islower():
        return False
    if index + 1 < len(tokens) and tokens[index + 1] == "(":
        return False
    if index > 0 and tokens[index - 1] in {".", "->"}:
        return False
    return True


def _alpha_equivalent(expected: str, observed: str) -> bool:
    expected_tokens = tuple(expected.split())
    observed_tokens = tuple(observed.split())
    if expected_tokens == observed_tokens:
        return True
    if len(expected_tokens) != len(observed_tokens):
        return False
    forward: dict[str, str] = {}
    reverse: dict[str, str] = {}
    for index, (left, right) in enumerate(
        zip(expected_tokens, observed_tokens, strict=True)
    ):
        if left == right:
            continue
        if not _is_local_identifier(expected_tokens, index):
            return False
        if not _is_local_identifier(observed_tokens, index):
            return False
        if forward.setdefault(left, right) != right:
            return False
        if reverse.setdefault(right, left) != left:
            return False
    return True


def _projection_records_match(
    expected: list[tuple[str, str, str, str | None]],
    observed: list[tuple[str, str, str, str | None]],
) -> bool:
    """Compare source projections as multisets, alpha-renaming conditions."""

    if len(expected) != len(observed):
        return False
    candidates = list(observed)

    def visit(index: int) -> bool:
        if index == len(expected):
            return True
        expected_uop, expected_primitive, expected_classification, expected_condition = (
            expected[index]
        )
        for candidate_index, candidate in enumerate(candidates):
            uop, primitive, classification, condition = candidate
            if (
                uop != expected_uop
                or primitive != expected_primitive
                or classification != expected_classification
                or (expected_condition is None) != (condition is None)
                or (
                    expected_condition is not None
                    and condition is not None
                    and not _alpha_equivalent(expected_condition, condition)
                )
            ):
                continue
            selected = candidates.pop(candidate_index)
            if visit(index + 1):
                return True
            candidates.insert(candidate_index, selected)
        return False

    return visit(0)


def source_rule_coherence_diagnostics(
    rule: SpecializationRule,
) -> tuple[str, ...]:
    """Return name-independent extraction inconsistencies, if any."""

    diagnostics: list[str] = []
    uop_parts = tuple(part for part in rule.parts if isinstance(part, UopPart))
    if rule.fast_action.kind == "uop":
        action_parts = tuple(
            part for part in uop_parts if part.name == rule.fast_action.uop
        )
        if len(action_parts) != 1:
            diagnostics.append("fast action does not identify one source member")
        else:
            action_part = action_parts[0]
            if (
                rule.fast_action.inputs
                != tuple(slot.name for slot in action_part.stack.inputs)
                or rule.fast_action.outputs
                != tuple(slot.name for slot in action_part.stack.outputs)
            ):
                diagnostics.append(
                    "fast-action stack projection differs from its "
                    "source-member witness"
                )
            if action_part.body_text and not _alpha_equivalent(
                action_part.body_text, rule.fast_action.body
            ):
                diagnostics.append(
                    "fast-action body differs from its source-member witness"
                )
            elif (
                not action_part.body_text
                and action_part.body_sha256 != _sha256(rule.fast_action.body)
            ):
                diagnostics.append(
                    "fast-action body differs from its source-member witness"
                )
    elif rule.fast_action.kind == "macro":
        fragments = _macro_body_fragments(rule.fast_action.body)
        if fragments is None or len(fragments) != len(uop_parts):
            diagnostics.append("expanded fast-action body differs from macro-member witnesses")
        elif not all(
            _alpha_equivalent(part.body_text, fragment)
            if part.body_text
            else part.body_sha256 == _sha256(fragment)
            for part, fragment in zip(uop_parts, fragments, strict=True)
        ):
            diagnostics.append(
                "expanded fast-action body differs from macro-member witnesses"
            )
        if uop_parts and (
            rule.fast_action.inputs
            != tuple(slot.name for slot in uop_parts[0].stack.inputs)
            or rule.fast_action.outputs
            != tuple(slot.name for slot in uop_parts[-1].stack.outputs)
        ):
            diagnostics.append(
                "fast-action stack projection differs from its "
                "macro-member witnesses"
            )

    source_parts = tuple(part for part in uop_parts if part.body_text)
    if source_parts:
        expected_exits: list[tuple[str, str, str, str | None]] = []
        expected_runtime: list[tuple[str, str, str, str | None]] = []
        try:
            for part in source_parts:
                tokens = part.body_text.split()
                for exit_kind, condition in _exit_conditions(tokens, part.name):
                    expected_exits.append(
                        (
                            part.name,
                            exit_kind,
                            _classify_exit(condition),
                            " ".join(condition),
                        )
                    )
                for primitive, arguments in _runtime_effect_calls(
                    tokens, part.name
                ):
                    condition_tokens = (
                        _first_macro_argument(arguments)
                        if primitive == "ERROR_IF"
                        else []
                    )
                    expected_runtime.append(
                        (
                            part.name,
                            primitive,
                            _classify_runtime_effect(
                                primitive, condition_tokens, tokens
                            ),
                            (
                                " ".join(condition_tokens)
                                if condition_tokens
                                else None
                            ),
                        )
                    )
        except ExtractionError:
            diagnostics.append("source-member body cannot be re-projected")
        verified_uops = {part.name for part in source_parts}
        observed_exits = [
            (item.uop, item.exit_kind, item.classification, item.condition)
            for item in rule.exits
            if item.uop in verified_uops
        ]
        observed_runtime = [
            (item.uop, item.primitive, item.classification, item.condition)
            for item in rule.runtime_effects
            if item.uop in verified_uops
        ]
        if not _projection_records_match(expected_exits, observed_exits):
            diagnostics.append("exit projection differs from source-member bodies")
        if not _projection_records_match(expected_runtime, observed_runtime):
            diagnostics.append(
                "runtime-effect projection differs from source-member bodies"
            )

    exit_keys = {
        (
            item.uop,
            item.exit_kind,
            " ".join(item.condition.split()),
            item.classification,
        )
        for item in rule.exits
    }
    guard_keys = {
        (
            item.uop,
            item.exit_kind,
            " ".join(item.condition.split()),
            "specialization_guard",
        )
        for item in rule.guards
    }
    extracted_guard_keys = {
        key for key in exit_keys if key[3] == "specialization_guard"
    }
    if guard_keys != extracted_guard_keys:
        diagnostics.append("guard projection differs from specialization exits")
    return tuple(dict.fromkeys(diagnostics))
