"""Typed semantic scopes shared by contracts and renderer terminals.

Atomic meanings are scoped by the kind of transition they justify, never by
the name of the Rocq renderer that happens to print the final proof.  A
renderer capability references one of these records and separately states
which source realizations it can materialize.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from ..effect_ir import digest


SEMANTIC_CAPABILITY_SCOPE_SCHEMA_VERSION = 1


class SemanticCapabilityError(ValueError):
    pass


@dataclass(frozen=True)
class SemanticCapabilityScope:
    schema_version: int
    scope_id: str
    production: str
    profile_kind: str
    claim_kind: str
    value_domain: str
    operation_domain: tuple[str, ...]
    semantic_domains: tuple[str, ...]
    macro_effects: tuple[
        tuple[tuple[int, int, int], tuple[int, int, int]], ...
    ]
    semantic_sha256: str = ""

    def with_identity(self) -> "SemanticCapabilityScope":
        operation_domain = tuple(sorted(set(self.operation_domain)))
        semantic_domains = tuple(sorted(set(self.semantic_domains)))
        macro_effects = tuple(sorted(set(self.macro_effects)))
        payload = {
            "schema_version": self.schema_version,
            "production": self.production,
            "profile_kind": self.profile_kind,
            "claim_kind": self.claim_kind,
            "value_domain": self.value_domain,
            "operation_domain": operation_domain,
            "semantic_domains": semantic_domains,
            "macro_effects": macro_effects,
        }
        semantic_sha256 = digest(payload)
        return replace(
            self,
            scope_id=f"semantic-capability.{semantic_sha256[:20]}.v1",
            operation_domain=operation_domain,
            semantic_domains=semantic_domains,
            macro_effects=macro_effects,
            semantic_sha256=semantic_sha256,
        )

    def validate(self) -> None:
        if (
            self.schema_version != SEMANTIC_CAPABILITY_SCOPE_SCHEMA_VERSION
            or self.production not in {"direct", "structural"}
            or self.claim_kind not in {
                "refinement",
                "refinement-refutation",
            }
            or not self.profile_kind
            or not self.value_domain
            or not self.operation_domain
            or not self.semantic_domains
            or not self.macro_effects
            or self != self.with_identity()
        ):
            raise SemanticCapabilityError(
                f"invalid typed semantic capability scope: {self.scope_id}"
            )


def semantic_capability_scope_from_payload(
    payload: dict[str, object],
) -> SemanticCapabilityScope:
    scope = SemanticCapabilityScope(
        schema_version=int(payload["schema_version"]),
        scope_id=str(payload["scope_id"]),
        production=str(payload["production"]),
        profile_kind=str(payload["profile_kind"]),
        claim_kind=str(payload["claim_kind"]),
        value_domain=str(payload["value_domain"]),
        operation_domain=tuple(
            str(item) for item in payload["operation_domain"]  # type: ignore[union-attr]
        ),
        semantic_domains=tuple(
            str(item) for item in payload["semantic_domains"]  # type: ignore[union-attr]
        ),
        macro_effects=tuple(
            (
                tuple(int(value) for value in item[0]),
                tuple(int(value) for value in item[1]),
            )
            for item in payload["macro_effects"]  # type: ignore[union-attr]
        ),  # type: ignore[arg-type]
        semantic_sha256=str(payload["semantic_sha256"]),
    )
    scope.validate()
    return scope


def load_semantic_capability_scopes() -> tuple[SemanticCapabilityScope, ...]:
    # Lazy import avoids a catalog/capability initialization cycle.
    from ..reviewed_atomic_catalog import semantic_capability_scope_payloads

    scopes = tuple(
        semantic_capability_scope_from_payload(payload)
        for payload in semantic_capability_scope_payloads()
    )
    if len({scope.scope_id for scope in scopes}) != len(scopes):
        raise SemanticCapabilityError("duplicate typed semantic capability scope")
    return scopes


def semantic_capability_scope_by_id(
    scope_id: str,
    scopes: Iterable[SemanticCapabilityScope] | None = None,
) -> SemanticCapabilityScope:
    available = tuple(load_semantic_capability_scopes() if scopes is None else scopes)
    matches = tuple(scope for scope in available if scope.scope_id == scope_id)
    if len(matches) != 1:
        raise SemanticCapabilityError(
            f"typed semantic capability scope is not unique: {scope_id}"
        )
    return matches[0]

