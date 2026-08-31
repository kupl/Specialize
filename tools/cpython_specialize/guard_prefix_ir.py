"""Common semantic vocabulary for source-proved guard prefixes.

The cases-generator may place a specialization guard in a dedicated uop or
inline it at the start of the action uop.  Once source-effect ordering proves
that the evaluations precede the first native/observable action, that layout
difference must not create a new proof schema or renderer variant.
"""

from __future__ import annotations

from typing import Iterable


GUARD_EVALUATION_PREFIX_PROTOCOL = (
    "guard-evaluation-prefix-before-native-action"
)


def canonical_action_exit_signature(
    signature: Iterable[tuple[str, str]],
    *,
    guard_prefix_proved: bool,
) -> tuple[tuple[str, str], ...]:
    """Erase only exits already proved to be guard-prefix evaluations."""

    return tuple(sorted(
        item for item in signature
        if not (
            guard_prefix_proved
            and item[1] == "specialization_guard"
        )
    ))


def canonical_exit_role(
    role: str,
    classification: str,
    *,
    guard_prefix_proved: bool,
) -> str:
    """Erase the uop-local placement of a proved guard-prefix exit.

    ``role`` records where the cases generator happened to place an exit.
    It is not a semantic distinction once SourceEffect ordering has proved
    that the exit is evaluated before the first native/observable action.
    All other exit classifications retain their exact source role.
    """

    if guard_prefix_proved and classification == "specialization_guard":
        return "guard"
    return role
