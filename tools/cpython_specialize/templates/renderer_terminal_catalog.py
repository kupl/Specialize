"""Compact, content-addressed terminals of the typed effect grammar.

Terminals contain no guard, action, stack, cache, or family matcher. They bind
an already selected typed production to a Rocq renderer and project a source
variant into renderer constructor names used by artifact routing.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path

from .schema import (
    ExtractionAdapterSpec,
    ProofClaimKind,
    TEMPLATE_SCHEMA_VERSION,
)


RENDERER_TERMINAL_CATALOG_SCHEMA_VERSION = 2
_PATH = Path(__file__).with_name("renderer_terminals.json")


class RendererTerminalCatalogError(ValueError):
    pass


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@dataclass(frozen=True)
class RendererBindingCase:
    selector: str
    bindings: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class RendererTerminal:
    schema_version: int
    terminal_id: str
    production: str
    renderer: str
    claim_kind: str
    default_value_domain: str
    selector_kind: str
    binding_namespace: str
    binding_cases: tuple[RendererBindingCase, ...]
    semantic_sha256: str

    def with_identity(self) -> "RendererTerminal":
        payload = {
            "schema_version": self.schema_version,
            "terminal_id": self.terminal_id,
            "production": self.production,
            "renderer": self.renderer,
            "claim_kind": self.claim_kind,
            "default_value_domain": self.default_value_domain,
            "selector_kind": self.selector_kind,
            "binding_namespace": self.binding_namespace,
            "binding_cases": tuple(
                {
                    "selector": case.selector,
                    "bindings": case.bindings,
                }
                for case in self.binding_cases
            ),
        }
        return replace(self, semantic_sha256=_digest(payload))

    def binding_case(self, selector: str) -> RendererBindingCase:
        matches = tuple(
            case for case in self.binding_cases if case.selector == selector
        )
        if len(matches) != 1:
            raise RendererTerminalCatalogError(
                "renderer binding selector is not unique: "
                f"{self.terminal_id}/{selector}"
            )
        return matches[0]

    def materialize_renderer_witness(self) -> ExtractionAdapterSpec:
        """Build the narrow compatibility view used by mature APIs."""

        return ExtractionAdapterSpec(
            schema_version=TEMPLATE_SCHEMA_VERSION,
            template_id=self.terminal_id,
            family="",
            value_domain=self.default_value_domain,
            semantic_boundary="typed-effect-grammar",
            action_kind="typed-layout",
            guard_predicate="typed-guard-ir",
            operations=(),
            helper_by_operation=(),
            required_runtime_effects=(),
            required_action_exit=None,
            proof_backend=self.renderer,
            specificity=0,
            claim_kind=ProofClaimKind(self.claim_kind),
        )


def _load() -> tuple[RendererTerminal, ...]:
    data = json.loads(_PATH.read_text())
    if (
        data.get("schema_version")
        != RENDERER_TERMINAL_CATALOG_SCHEMA_VERSION
        or data.get("grammar_productions")
        != ["helper-contract", "direct", "structural"]
    ):
        raise RendererTerminalCatalogError(
            "unsupported typed renderer terminal catalog"
        )
    terminals = tuple(
        RendererTerminal(
            schema_version=int(item["schema_version"]),
            terminal_id=str(item["terminal_id"]),
            production=str(item["production"]),
            renderer=str(item["renderer"]),
            claim_kind=str(item["claim_kind"]),
            default_value_domain=str(item["default_value_domain"]),
            selector_kind=str(item["selector_kind"]),
            binding_namespace=str(item["binding_namespace"]),
            binding_cases=tuple(
                RendererBindingCase(
                    selector=str(case["selector"]),
                    bindings=tuple(
                        (str(binding[0]), str(binding[1]))
                        for binding in case["bindings"]
                    ),
                )
                for case in item["binding_cases"]
            ),
            semantic_sha256=str(item["semantic_sha256"]),
        )
        for item in data["terminals"]
    )
    if len(terminals) != 49 or len({item.terminal_id for item in terminals}) != 49:
        raise RendererTerminalCatalogError(
            "typed renderer terminal catalog is incomplete or ambiguous"
        )
    expected_counts = {"helper-contract": 2, "direct": 11, "structural": 36}
    counts = {
        production: sum(item.production == production for item in terminals)
        for production in expected_counts
    }
    if counts != expected_counts:
        raise RendererTerminalCatalogError(
            f"typed renderer terminal production drift: {counts!r}"
        )
    for terminal in terminals:
        selectors = tuple(case.selector for case in terminal.binding_cases)
        if (
            terminal.schema_version
            != RENDERER_TERMINAL_CATALOG_SCHEMA_VERSION
            or terminal.production not in expected_counts
            or terminal.claim_kind
            not in {"refinement", "refinement-refutation"}
            or terminal.selector_kind
            not in {
                "none",
                "comparison-domain",
                "subscript-variant",
                "construction-variant",
            }
            or len(selectors) != len(set(selectors))
            or terminal != terminal.with_identity()
        ):
            raise RendererTerminalCatalogError(
                f"invalid renderer terminal identity: {terminal.terminal_id}"
            )
        if (terminal.selector_kind == "none") != (not terminal.binding_cases):
            raise RendererTerminalCatalogError(
                f"renderer terminal selector/case drift: {terminal.terminal_id}"
            )
        terminal.materialize_renderer_witness()
    return terminals


RENDERER_TERMINALS = _load()


def registered_renderer_terminals() -> tuple[RendererTerminal, ...]:
    return RENDERER_TERMINALS


def registered_renderer_witnesses() -> tuple[ExtractionAdapterSpec, ...]:
    """Compatibility materialization for APIs that only need id/backend."""

    return tuple(
        terminal.materialize_renderer_witness()
        for terminal in RENDERER_TERMINALS
    )


def renderer_terminal_by_id(terminal_id: str) -> RendererTerminal:
    matches = tuple(
        item for item in RENDERER_TERMINALS if item.terminal_id == terminal_id
    )
    if len(matches) != 1:
        raise RendererTerminalCatalogError(
            f"renderer terminal is not uniquely registered: {terminal_id}"
        )
    return matches[0]
