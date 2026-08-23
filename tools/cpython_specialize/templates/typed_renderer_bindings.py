"""Project typed source evidence into legacy Rocq renderer parameters.

This module performs no semantic matching. The effect/layout grammar and
atomic contracts have already selected a unique renderer terminal; the code
below only chooses that terminal's constructor spelling and stable artifact
parameters from typed evidence fields.
"""

from __future__ import annotations

from .families.truthiness import resolve_truthiness_composition
from .normalize import NormalizedRule
from .renderer_terminal_catalog import (
    RendererTerminal,
    RendererTerminalCatalogError,
    renderer_terminal_by_id,
)


def _selector(terminal: RendererTerminal, rule: NormalizedRule) -> str | None:
    if terminal.selector_kind == "none":
        return None
    if terminal.selector_kind == "construction-variant":
        return rule.construction_variant_id
    if terminal.selector_kind == "subscript-variant":
        return rule.subscript_variant_id
    if terminal.selector_kind == "comparison-domain":
        return rule.comparison_value_domain
    raise RendererTerminalCatalogError(
        f"unknown renderer selector kind: {terminal.selector_kind}"
    )


def typed_renderer_bindings(
    terminal_id: str,
    rule: NormalizedRule,
) -> tuple[tuple[str, str], ...]:
    """Return renderer-only bindings for an already selected terminal."""

    terminal = renderer_terminal_by_id(terminal_id)
    case_bindings: tuple[tuple[str, str], ...] = ()
    selector = _selector(terminal, rule)
    if terminal.selector_kind != "none":
        if selector is None:
            raise RendererTerminalCatalogError(
                f"renderer terminal lacks typed selector evidence: {terminal_id}"
            )
        case_bindings = terminal.binding_case(selector).bindings

    case_map = dict(case_bindings)
    value_domain = case_map.get(
        "value_domain", terminal.default_value_domain
    )
    values: list[tuple[str, str]] = [
        ("family", rule.family),
        ("value_domain", value_domain),
        ("semantic_boundary", rule.action.semantic_boundary),
        ("operation", rule.action.semantic_operation or ""),
        ("generic_operation", rule.generic_operation or ""),
    ]
    if rule.action.helper is not None:
        values.append(("helper", rule.action.helper))
    if rule.sequence_container is not None:
        values.extend(
            (
                ("sequence_container", rule.sequence_container),
                ("sequence_arity_mode", rule.sequence_arity_mode or ""),
                (
                    "sequence_fixed_arity",
                    ""
                    if rule.sequence_fixed_arity is None
                    else str(rule.sequence_fixed_arity),
                ),
            )
        )

    if terminal_id == "truthiness.exact-value.v1":
        composition = resolve_truthiness_composition(rule)
        if composition is None:
            raise RendererTerminalCatalogError(
                "truthiness renderer lacks a typed component composition"
            )
        values[1] = ("value_domain", composition.guard_domain)
        values.extend(
            (
                ("installed_domain", composition.installed_domain or ""),
                ("truth_kind", composition.rocq_kind),
                ("truth_action_semantic", composition.action.semantic_id),
                ("truth_stack_protocol", composition.stack.protocol),
                ("truth_component_sha256", composition.semantic_sha256),
            )
        )

    if terminal.production == "structural":
        values.extend(
            (name, value)
            for name, value in (
                (
                    "installation_invariant",
                    rule.construction_installation_invariant,
                ),
                (
                    "producer_consumer_protocol",
                    rule.construction_producer_consumer_protocol,
                ),
                (
                    "stability_protocol",
                    rule.construction_stability_protocol,
                ),
                (
                    "execution_protocol",
                    rule.construction_execution_protocol,
                ),
            )
            if value is not None
        )

    values.extend(
        binding for binding in case_bindings if binding[0] != "value_domain"
    )
    names = tuple(name for name, _value in values)
    if len(names) != len(set(names)):
        raise RendererTerminalCatalogError(
            f"renderer bindings contain duplicate names: {terminal_id}"
        )
    return tuple(values)
