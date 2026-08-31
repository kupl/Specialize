"""Classify proof-contract authorities without conflating source with review.

The proof plan uses ``source_contract`` as an authority pointer.  Reviewed
semantic specifications retain the ``trusted:``/``trusted-hybrid:`` forms.
Content-addressed CompCert receipts and structural facts extracted from the
selected CPython source use derived forms and therefore do not count as
hand-written helper contracts.
"""

from __future__ import annotations

import re
from typing import Literal, Protocol


_DERIVED_CONTRACT_AUTHORITY = re.compile(
    r"^(?:compcert|source-derived)-[a-z0-9-]+:[0-9a-f]{64}$"
)


ContractAuthorityKind = Literal[
    "source-derived",
    "reviewed-helper-semantics",
    "reviewed-whole-uop-transition",
    "reviewed-whole-macro-transition",
    "reviewed-observation-frontier",
    "reviewed-other",
]


class _ContractLike(Protocol):
    source_contract: str
    semantic_boundary: str


def is_source_derived_contract_authority(source_contract: str) -> bool:
    """Return whether an authority is content-addressed derived evidence."""

    return _DERIVED_CONTRACT_AUTHORITY.fullmatch(source_contract) is not None


def derived_contract_authority_digest(source_contract: str) -> str | None:
    """Return the bound evidence digest, if this is a derived authority."""

    if not is_source_derived_contract_authority(source_contract):
        return None
    return source_contract.rpartition(":")[-1]


def contract_authority_kind(contract: _ContractLike) -> ContractAuthorityKind:
    """Return the proof-authority class of one selected requirement.

    The distinction is intentionally semantic.  ``trusted:uop`` and
    ``trusted:macro`` approve an entire specialized transition, while
    ``trusted-hybrid`` approves only a named observation frontier.  Neither is
    a C-helper denotation.  A remaining plain reviewed authority counts as a
    helper semantic only when its boundary explicitly says that it denotes a
    helper/C fragment; helper-ness is never guessed from a C-looking name.
    """

    source_contract = contract.source_contract
    if is_source_derived_contract_authority(source_contract):
        return "source-derived"
    if source_contract.startswith("trusted:uop:"):
        return "reviewed-whole-uop-transition"
    if source_contract.startswith("trusted:macro:"):
        return "reviewed-whole-macro-transition"
    if source_contract.startswith("trusted-hybrid:"):
        return "reviewed-observation-frontier"
    if source_contract.startswith("trusted:"):
        boundary = contract.semantic_boundary.lower()
        if "helper" in boundary or "c-fragment" in boundary:
            return "reviewed-helper-semantics"
    return "reviewed-other"
