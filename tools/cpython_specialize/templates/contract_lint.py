from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from enum import Enum
import re
from typing import Iterable

from .contract_authority import (
    derived_contract_authority_digest,
    is_source_derived_contract_authority,
)
from .schema import ContractPredicate, ContractRequirement, ProofPlan


class ContractLintSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class ContractLintCode(str, Enum):
    MISSING_STABLE_ID = "missing-stable-id"
    UNVERSIONED_ID = "unversioned-id"
    MISSING_TRUSTED_SOURCE = "missing-trusted-source"
    MISSING_PROVENANCE = "missing-provenance"
    HIDDEN_PROFILE_EXCLUSION = "hidden-profile-exclusion"
    PROFILE_EXCLUSION_MISMATCH = "profile-exclusion-mismatch"
    CONFLICTING_CONTRACT_ID = "conflicting-contract-id"
    CONFLICTING_HELPER_SCOPE = "conflicting-helper-scope"
    CATALOG_SEMANTICS_MISMATCH = "catalog-semantics-mismatch"
    OVER_STRONG_PRECONDITION = "over-strong-precondition"
    CONTRADICTORY_POSTCONDITION = "contradictory-postcondition"
    UNUSED_CONTRACT = "unused-contract"


@dataclass(frozen=True)
class ContractLintDiagnostic:
    severity: ContractLintSeverity
    code: ContractLintCode
    contract_id: str | None
    source_contract: str | None
    opcodes: tuple[str, ...]
    message: str

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["severity"] = self.severity.value
        payload["code"] = self.code.value
        payload["opcodes"] = list(self.opcodes)
        return payload


@dataclass(frozen=True)
class ContractCatalogEntry:
    contract_id: str
    template_id: str
    helper: str | None
    preconditions: tuple[ContractPredicate, ...] = ()
    postconditions: tuple[ContractPredicate, ...] = ()


CONTRACT_CATALOG_SCOPE = "pure-binary-contracts.v1"


PURE_BINARY_CONTRACT_CATALOG = tuple(
    ContractCatalogEntry(
        contract_id,
        template_id,
        helper,
        (
            ContractPredicate("left", "python-value-domain", value_domain),
            ContractPredicate("right", "python-value-domain", value_domain),
            (
                ContractPredicate(
                    "c-arithmetic",
                    "verification-status",
                    "source-bound-kernel-proved",
                )
                if template_id == "pure.exact-compact-int-binary.v1"
                else ContractPredicate(
                    "fast-expression", "binary-operation", operation
                )
            ),
            *(
                (
                    ContractPredicate(
                        "c-arithmetic", "binary-operation", operation
                    ),
                )
                if template_id == "pure.exact-compact-int-binary.v1"
                else ()
            ),
            ContractPredicate("result-allocation", "outcome", "success"),
        ),
        (
            ContractPredicate("result", "python-value-domain", result_domain),
            ContractPredicate(
                "result",
                (
                    "denotes-verified-c-arithmetic"
                    if template_id == "pure.exact-compact-int-binary.v1"
                    else "denotes-binary-operation"
                ),
                operation,
            ),
        ),
    )
    for contract_id, template_id, helper, value_domain, result_domain, operation in (
        *(
            (
                f"cpython.compact-long-representation.{operation}.v1",
                "pure.exact-compact-int-binary.v1",
                None,
                "exact-compact-int",
                "exact-int",
                operation,
            )
            for operation in ("add", "multiply", "subtract")
        ),
        *(
            (
                f"cpython.exact-float-direct.{operation}.v1",
                "pure.exact-float-binary.v1",
                None,
                "exact-float",
                "exact-float",
                operation,
            )
            for operation in ("add", "multiply", "subtract")
        ),
        *(
            (
                f"cpython.long.{operation}.v1",
                "pure.exact-int-consuming-binary.v1",
                f"_PyLong_{operation.title()}",
                "exact-int",
                "exact-int",
                operation,
            )
            for operation in ("add", "multiply", "subtract")
        ),
        *(
            (
                f"cpython.float-consume-inputs.{operation}.v1",
                "pure.exact-float-consuming-binary.v1",
                "_PyFloat_FromDouble_ConsumeInputs",
                "exact-float",
                "exact-float",
                operation,
            )
            for operation in ("add", "multiply", "subtract")
        ),
    )
)


_VERSIONED_CONTRACT_ID = re.compile(
    r"^[a-z0-9][a-z0-9._-]*\.v[1-9][0-9]*$"
)
def _has_valid_contract_authority(contract: ContractRequirement) -> bool:
    if contract.source_contract.startswith(("trusted:", "trusted-hybrid:")):
        return True
    if not is_source_derived_contract_authority(contract.source_contract):
        return False
    digest = derived_contract_authority_digest(contract.source_contract)
    if digest is None or digest not in contract.provenance:
        return False
    if contract.source_contract.startswith("compcert-"):
        return "CompCert " in contract.provenance
    return "source" in contract.provenance.lower()


def _diagnostic(
    code: ContractLintCode,
    *,
    contract_id: str | None,
    source_contract: str | None,
    opcodes: Iterable[str],
    message: str,
    severity: ContractLintSeverity = ContractLintSeverity.ERROR,
) -> ContractLintDiagnostic:
    return ContractLintDiagnostic(
        severity=severity,
        code=code,
        contract_id=contract_id,
        source_contract=source_contract,
        opcodes=tuple(sorted(set(opcodes))),
        message=message,
    )


def _predicate_key(predicate: ContractPredicate) -> tuple[str, str]:
    return predicate.subject, predicate.relation


def _predicates_overlap(
    left: tuple[ContractPredicate, ...],
    right: tuple[ContractPredicate, ...],
) -> bool:
    left_values = {_predicate_key(predicate): predicate.value for predicate in left}
    right_values = {_predicate_key(predicate): predicate.value for predicate in right}
    return all(
        key not in right_values or right_values[key] == value
        for key, value in left_values.items()
    )


def _contradictory_postcondition_keys(
    left: tuple[ContractPredicate, ...],
    right: tuple[ContractPredicate, ...],
) -> tuple[tuple[str, str], ...]:
    left_values = {_predicate_key(predicate): predicate.value for predicate in left}
    right_values = {_predicate_key(predicate): predicate.value for predicate in right}
    return tuple(
        sorted(
            key
            for key, value in left_values.items()
            if key in right_values and right_values[key] != value
        )
    )


def lint_selected_contracts(
    plans: Iterable[ProofPlan],
    *,
    catalog: tuple[ContractCatalogEntry, ...] = PURE_BINARY_CONTRACT_CATALOG,
) -> tuple[ContractLintDiagnostic, ...]:
    """Lint the selected contract set independently from contract generation.

    This validator deliberately consumes only the serialized ProofPlans.  It
    therefore catches report mutation and generator mistakes instead of
    trusting the registry function that produced the requirements.
    """

    entries: list[tuple[str, tuple[str, ...], ContractRequirement]] = []
    diagnostics: list[ContractLintDiagnostic] = []
    for plan in plans:
        profile = tuple(plan.profile_exclusions)
        for contract in plan.contracts:
            entries.append((plan.opcode, profile, contract))
            contract_id = contract.contract_id or None
            source_contract = contract.source_contract or None
            if not contract.contract_id:
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.MISSING_STABLE_ID,
                        contract_id=None,
                        source_contract=source_contract,
                        opcodes=(plan.opcode,),
                        message=f"{plan.opcode}: contract has no stable id",
                    )
                )
            elif _VERSIONED_CONTRACT_ID.fullmatch(contract.contract_id) is None:
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.UNVERSIONED_ID,
                        contract_id=contract.contract_id,
                        source_contract=source_contract,
                        opcodes=(plan.opcode,),
                        message=(
                            f"{plan.opcode}: contract id {contract.contract_id!r} "
                            "is not explicitly versioned"
                        ),
                    )
                )
            if not _has_valid_contract_authority(contract):
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.MISSING_TRUSTED_SOURCE,
                        contract_id=contract_id,
                        source_contract=source_contract,
                        opcodes=(plan.opcode,),
                        message=(
                            f"{plan.opcode}: contract has neither a reviewed "
                            "source nor checked CompCert evidence annotation"
                        ),
                    )
                )
            if not contract.provenance.strip():
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.MISSING_PROVENANCE,
                        contract_id=contract_id,
                        source_contract=source_contract,
                        opcodes=(plan.opcode,),
                        message=f"{plan.opcode}: contract has no provenance",
                    )
                )
            if not contract.exclusions:
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.HIDDEN_PROFILE_EXCLUSION,
                        contract_id=contract_id,
                        source_contract=source_contract,
                        opcodes=(plan.opcode,),
                        message=(
                            f"{plan.opcode}: contract hides its proof-profile exclusions"
                        ),
                    )
                )
            elif tuple(contract.exclusions) != profile:
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.PROFILE_EXCLUSION_MISMATCH,
                        contract_id=contract_id,
                        source_contract=source_contract,
                        opcodes=(plan.opcode,),
                        message=(
                            f"{plan.opcode}: contract {contract.contract_id!r} "
                            "exclusions differ from the ProofPlan profile"
                        ),
                    )
                )

    by_id: dict[str, list[tuple[str, ContractRequirement]]] = defaultdict(list)
    by_helper_boundary: dict[
        tuple[str, str], list[tuple[str, ContractRequirement]]
    ] = defaultdict(list)
    for opcode, _profile, contract in entries:
        if contract.contract_id:
            by_id[contract.contract_id].append((opcode, contract))
        if contract.source_contract:
            by_helper_boundary[
                (contract.source_contract, contract.semantic_boundary)
            ].append((opcode, contract))

    for contract_id, grouped in sorted(by_id.items()):
        signatures = {
            (
                contract.semantic_boundary,
                tuple(contract.exclusions),
                tuple(contract.preconditions),
                tuple(contract.postconditions),
            )
            for _opcode, contract in grouped
        }
        if len(signatures) > 1:
            diagnostics.append(
                _diagnostic(
                    ContractLintCode.CONFLICTING_CONTRACT_ID,
                    contract_id=contract_id,
                    source_contract=None,
                    opcodes=(opcode for opcode, _contract in grouped),
                    message=(
                        f"contract id {contract_id!r} has conflicting semantic "
                        "boundaries or proof profiles"
                    ),
                )
            )

    catalog_by_id = {entry.contract_id: entry for entry in catalog}
    for contract_id, grouped in sorted(by_id.items()):
        catalog_entry = catalog_by_id.get(contract_id)
        if catalog_entry is None:
            continue
        expected_preconditions = set(catalog_entry.preconditions)
        expected_postconditions = set(catalog_entry.postconditions)
        for opcode, contract in grouped:
            actual_preconditions = set(contract.preconditions)
            actual_postconditions = set(contract.postconditions)
            missing_preconditions = expected_preconditions - actual_preconditions
            if (
                missing_preconditions
                or actual_postconditions != expected_postconditions
            ):
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.CATALOG_SEMANTICS_MISMATCH,
                        contract_id=contract_id,
                        source_contract=contract.source_contract,
                        opcodes=(opcode,),
                        message=(
                            f"{opcode}: contract {contract_id!r} typed semantics "
                            "differ from the reviewed catalog"
                        ),
                    )
                )
            extra_preconditions = actual_preconditions - expected_preconditions
            if extra_preconditions:
                diagnostics.append(
                    _diagnostic(
                        ContractLintCode.OVER_STRONG_PRECONDITION,
                        contract_id=contract_id,
                        source_contract=contract.source_contract,
                        opcodes=(opcode,),
                        message=(
                            f"{opcode}: contract {contract_id!r} assumes "
                            f"{len(extra_preconditions)} precondition atom(s) "
                            "beyond the reviewed template boundary"
                        ),
                        severity=ContractLintSeverity.WARNING,
                    )
                )

    for (source_contract, boundary), grouped in sorted(
        by_helper_boundary.items()
    ):
        exclusion_sets = {
            tuple(contract.exclusions) for _opcode, contract in grouped
        }
        if len(exclusion_sets) > 1:
            diagnostics.append(
                _diagnostic(
                    ContractLintCode.CONFLICTING_HELPER_SCOPE,
                    contract_id=None,
                    source_contract=source_contract,
                    opcodes=(opcode for opcode, _contract in grouped),
                    message=(
                        f"trusted source {source_contract!r} has conflicting profiles "
                        f"for semantic boundary {boundary!r}"
                    ),
                )
            )
        contradictory_keys: set[tuple[str, str]] = set()
        for index, (_left_opcode, left_contract) in enumerate(grouped):
            for _right_opcode, right_contract in grouped[index + 1 :]:
                if _predicates_overlap(
                    left_contract.preconditions, right_contract.preconditions
                ):
                    contradictory_keys.update(
                        _contradictory_postcondition_keys(
                            left_contract.postconditions,
                            right_contract.postconditions,
                        )
                    )
        if contradictory_keys:
            diagnostics.append(
                _diagnostic(
                    ContractLintCode.CONTRADICTORY_POSTCONDITION,
                    contract_id=None,
                    source_contract=source_contract,
                    opcodes=(opcode for opcode, _contract in grouped),
                    message=(
                        f"trusted source {source_contract!r} has contradictory "
                        f"postconditions under overlapping preconditions for "
                        f"semantic boundary {boundary!r}: "
                        + ", ".join(
                            f"{subject}/{relation}"
                            for subject, relation in sorted(contradictory_keys)
                        )
                    ),
                )
            )

    selected_ids = {
        contract.contract_id
        for _opcode, _profile, contract in entries
        if contract.contract_id
    }
    for entry in catalog:
        if entry.contract_id not in selected_ids:
            diagnostics.append(
                _diagnostic(
                    ContractLintCode.UNUSED_CONTRACT,
                    contract_id=entry.contract_id,
                    source_contract=(
                        f"trusted:{entry.helper}" if entry.helper else None
                    ),
                    opcodes=(),
                    message=(
                        f"catalog contract {entry.contract_id!r} is unused by "
                        "the selected specialization set"
                    ),
                    severity=ContractLintSeverity.WARNING,
                )
            )

    return tuple(
        sorted(
            diagnostics,
            key=lambda diagnostic: (
                diagnostic.code.value,
                diagnostic.contract_id or "",
                diagnostic.source_contract or "",
                diagnostic.opcodes,
                diagnostic.message,
            ),
        )
    )


def contract_lint_summary(plans: Iterable[ProofPlan]) -> dict[str, object]:
    plans = tuple(plans)
    diagnostics = lint_selected_contracts(plans)
    severity_counts = Counter(
        diagnostic.severity.value for diagnostic in diagnostics
    )
    code_counts = Counter(diagnostic.code.value for diagnostic in diagnostics)
    selected_ids = {
        contract.contract_id
        for plan in plans
        for contract in plan.contracts
        if contract.contract_id
    }
    error_count = severity_counts.get(ContractLintSeverity.ERROR.value, 0)
    warning_count = severity_counts.get(ContractLintSeverity.WARNING.value, 0)
    return {
        "schema_version": 2,
        "catalog_scope": CONTRACT_CATALOG_SCOPE,
        "catalog_contract_count": len(PURE_BINARY_CONTRACT_CATALOG),
        "selected_contract_count": len(selected_ids),
        "status": (
            "failed"
            if error_count
            else ("passed-with-warnings" if warning_count else "passed")
        ),
        "severity_counts": dict(sorted(severity_counts.items())),
        "code_counts": dict(sorted(code_counts.items())),
        "diagnostics": [diagnostic.to_dict() for diagnostic in diagnostics],
    }
