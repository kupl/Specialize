"""Deterministic trusted-computing-base inventory for one proof run."""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Iterable

from ..compact_long_c_verification import CompactLongCVerificationReport
from ..compcert_bridge import CompCertClightEvidence
from .contracts import PROFILE_EXCLUSIONS
from .contract_authority import (
    ContractAuthorityKind,
    contract_authority_kind,
    is_source_derived_contract_authority,
)
from .manifest import (
    RunManifest,
    _sha256_paths,
    canonical_json,
    sha256_file,
    sha256_text,
)
from .schema import ProofPlan
from .template_soundness import template_soundness_inventory


TCB_INVENTORY_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class TrustedComponent:
    component_id: str
    category: str
    trust_role: str
    identity: str
    content_sha256: str
    tracked_dirty: bool | None


@dataclass(frozen=True)
class TCBInventory:
    schema_version: int
    inventory_id: str
    run_id: str
    components: tuple[TrustedComponent, ...]
    selected_contract_count: int
    selected_contracts_sha256: str
    selected_trusted_contract_count: int
    selected_trusted_contracts_sha256: str
    selected_derived_contract_count: int
    selected_derived_contracts_sha256: str
    selected_reviewed_helper_contract_count: int
    selected_reviewed_helper_contracts_sha256: str
    selected_reviewed_whole_transition_count: int
    selected_reviewed_whole_transitions_sha256: str
    selected_reviewed_frontier_count: int
    selected_reviewed_frontiers_sha256: str
    selected_reviewed_other_count: int
    selected_reviewed_other_sha256: str
    excluded_runtime_feature_count: int
    proof_profile_sha256: str

    def identity_payload(self) -> dict[str, object]:
        payload = asdict(self)
        del payload["inventory_id"]
        return payload

    def expected_inventory_id(self) -> str:
        return sha256_text(canonical_json(self.identity_payload()))

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _selected_contract_payloads(
    plans: Iterable[ProofPlan],
    *,
    derived: bool | None = None,
    authority_kinds: frozenset[ContractAuthorityKind] | None = None,
) -> tuple[str, ...]:
    return tuple(
        sorted(
            {
                canonical_json(asdict(contract))
                for plan in plans
                for contract in plan.contracts
                if derived is None
                or is_source_derived_contract_authority(
                    contract.source_contract
                )
                is derived
                if authority_kinds is None
                or contract_authority_kind(contract) in authority_kinds
            }
        )
    )


def _runtime_binary(project_root: Path, local_name: str, fallback: Path) -> Path:
    local = project_root / local_name
    return local if local.is_file() else fallback


def build_tcb_inventory(
    *,
    manifest: RunManifest,
    plans: Iterable[ProofPlan],
    project_root: Path,
    c_helper_verification: CompactLongCVerificationReport | None = None,
    compcert_evidence: Iterable[CompCertClightEvidence] = (),
) -> TCBInventory:
    """List every non-source premise trusted by the automated proof result."""

    project_root = project_root.resolve()
    cris_root = project_root / "CRIS"
    observation_boundary = (
        project_root / "sequential/cpython_common/Specialization.v"
    )
    template_core = project_root / "sequential/cpython_common/TemplateCore.v"
    rocq_binary = _runtime_binary(
        project_root, "_opam/bin/rocq", Path("/usr/bin/rocq")
    )
    python_binary = Path(sys.executable).resolve()
    plans = tuple(plans)
    compcert_evidence = tuple(compcert_evidence)
    contracts = _selected_contract_payloads(plans)
    trusted_contracts = _selected_contract_payloads(plans, derived=False)
    derived_contracts = _selected_contract_payloads(plans, derived=True)
    reviewed_helper_contracts = _selected_contract_payloads(
        plans, authority_kinds=frozenset({"reviewed-helper-semantics"})
    )
    reviewed_whole_transitions = _selected_contract_payloads(
        plans,
        authority_kinds=frozenset({
            "reviewed-whole-uop-transition",
            "reviewed-whole-macro-transition",
        }),
    )
    reviewed_frontiers = _selected_contract_payloads(
        plans, authority_kinds=frozenset({"reviewed-observation-frontier"})
    )
    reviewed_other = _selected_contract_payloads(
        plans, authority_kinds=frozenset({"reviewed-other"})
    )
    contracts_sha256 = sha256_text(canonical_json(contracts))
    trusted_contracts_sha256 = sha256_text(
        canonical_json(trusted_contracts)
    )
    derived_contracts_sha256 = sha256_text(
        canonical_json(derived_contracts)
    )
    reviewed_helper_contracts_sha256 = sha256_text(
        canonical_json(reviewed_helper_contracts)
    )
    reviewed_whole_transitions_sha256 = sha256_text(
        canonical_json(reviewed_whole_transitions)
    )
    reviewed_frontiers_sha256 = sha256_text(
        canonical_json(reviewed_frontiers)
    )
    reviewed_other_sha256 = sha256_text(canonical_json(reviewed_other))
    soundness_entries = template_soundness_inventory()
    soundness_payload = tuple(
        {
            **asdict(entry),
            "theorem_source_sha256": entry.source_sha256(project_root),
        }
        for entry in soundness_entries
    )
    components = [
        TrustedComponent(
            component_id="cpython-cases-generator",
            category="source-front-end",
            trust_role=(
                "parses bytecodes.c into the analyzer model consumed by the extractor"
            ),
            identity=manifest.source_commit,
            content_sha256=manifest.source_analyzer_sha256,
            tracked_dirty=manifest.source_tracked_dirty,
        ),
        TrustedComponent(
            component_id="specialization-proof-implementation",
            category="custom-verifier",
            trust_role=(
                "extracts, normalizes, matches, generates, and validates proof plans"
            ),
            identity=manifest.project_revision,
            content_sha256=manifest.proof_implementation_sha256,
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="structural-template-registry",
            category="proof-schema",
            trust_role=(
                "supplies parameterized renderer capabilities after source atoms "
                "have assembled the proof blueprint"
            ),
            identity="registered-templates",
            content_sha256=manifest.template_registry_sha256,
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="template-soundness-theorems",
            category="proof-schema",
            trust_role=(
                "supplies parameterized obligation-lifting and structural "
                "template soundness theorems"
            ),
            identity=f"registered-template-soundness:{len(soundness_entries)}",
            content_sha256=sha256_text(canonical_json(soundness_payload)),
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="trusted-contract-registry",
            category="imaginary-specification",
            trust_role=(
                "axiomatizes approved predicate/action-precondition meanings, "
                "C helper semantics and Rocq bindings, and the common atomic "
                "catalog consumed by direct, stateful, and source evidence"
            ),
            identity="approved-helper-and-common-atomic-contracts",
            content_sha256=manifest.contract_registry_sha256,
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="selected-trusted-contracts",
            category="imaginary-specification",
            trust_role="records the exact contract subset consumed by this run",
            identity=f"count={len(trusted_contracts)}",
            content_sha256=trusted_contracts_sha256,
            tracked_dirty=None,
        ),
        TrustedComponent(
            component_id="selected-derived-evidence-contracts",
            category="source-translation-evidence",
            trust_role=(
                "records contracts backed by content-bound source facts or "
                "kernel-checked CompCert evidence rather than review"
            ),
            identity=f"count={len(derived_contracts)}",
            content_sha256=derived_contracts_sha256,
            tracked_dirty=None,
        ),
        TrustedComponent(
            component_id="proof-profile",
            category="scope-assumption",
            trust_role="defines runtime features excluded from the initial model",
            identity=manifest.proof_profile_id,
            content_sha256=manifest.proof_profile_sha256,
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="contextual-observation-boundary",
            category="semantic-definition",
            trust_role="defines conditional contextual refinement and dispatch",
            identity=manifest.observation_boundary_id,
            content_sha256=sha256_file(observation_boundary),
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="template-core-interface",
            category="semantic-definition",
            trust_role=(
                "defines state/outcome/observation and reusable conditional "
                "specialization refinement"
            ),
            identity="TemplateCore.v",
            content_sha256=sha256_file(template_core),
            tracked_dirty=manifest.project_tracked_dirty,
        ),
        TrustedComponent(
            component_id="cris-framework",
            category="proof-framework",
            trust_role="supplies contextual-refinement definitions and lemmas",
            identity=manifest.cris_revision,
            content_sha256=_sha256_paths(
                cris_root, tuple(cris_root.rglob("*.v"))
            ),
            tracked_dirty=manifest.cris_tracked_dirty,
        ),
        TrustedComponent(
            component_id="rocq-kernel",
            category="proof-kernel",
            trust_role="checks generated theorem and witness artifacts",
            identity=manifest.rocq_version,
            content_sha256=(
                sha256_file(rocq_binary) if rocq_binary.is_file() else "unavailable"
            ),
            tracked_dirty=None,
        ),
        TrustedComponent(
            component_id="python-runtime",
            category="generator-runtime",
            trust_role="executes analyzer, extractor, matcher, and validators",
            identity=manifest.python_version,
            content_sha256=sha256_file(python_binary),
            tracked_dirty=None,
        ),
    ]
    if c_helper_verification is not None:
        receipt_hash = sha256_text(
            canonical_json(c_helper_verification.to_dict())
        )
        components.insert(
            2,
            TrustedComponent(
                component_id="integer-helper-c-translation-validator",
                category="source-translation-validator",
                trust_role=(
                    "binds compact helper fragments and legacy integer "
                    "dispatches to kernel-checked arithmetic plus explicit "
                    "big-int frontier contracts"
                ),
                identity=(
                    "source-bound-receipts:"
                    f"{c_helper_verification.verified_helper_count}"
                ),
                content_sha256=receipt_hash,
                tracked_dirty=manifest.project_tracked_dirty,
            ),
        )
    if compcert_evidence:
        evidence_payload = tuple(
            sorted(
                (item.to_dict() for item in compcert_evidence),
                key=lambda item: str(item["evidence_id"]),
            )
        )
        versions = tuple(
            sorted({item.compcert_version for item in compcert_evidence})
        )
        components.insert(
            2,
            TrustedComponent(
                component_id="compcert-guard-selected-c-evidence",
                category="source-translation-validator",
                trust_role=(
                    "compiles guard-selected fast/generic C observations to "
                    "Clight and binds their kernel-checked relational proofs"
                ),
                identity=(
                    f"evidence={len(compcert_evidence)};versions="
                    + ",".join(versions)
                ),
                content_sha256=sha256_text(
                    canonical_json(evidence_payload)
                ),
                tracked_dirty=None,
            ),
        )
    inventory = TCBInventory(
        schema_version=TCB_INVENTORY_SCHEMA_VERSION,
        inventory_id="",
        run_id=manifest.run_id,
        components=tuple(components),
        selected_contract_count=len(contracts),
        selected_contracts_sha256=contracts_sha256,
        selected_trusted_contract_count=len(trusted_contracts),
        selected_trusted_contracts_sha256=trusted_contracts_sha256,
        selected_derived_contract_count=len(derived_contracts),
        selected_derived_contracts_sha256=derived_contracts_sha256,
        selected_reviewed_helper_contract_count=(
            len(reviewed_helper_contracts)
        ),
        selected_reviewed_helper_contracts_sha256=(
            reviewed_helper_contracts_sha256
        ),
        selected_reviewed_whole_transition_count=(
            len(reviewed_whole_transitions)
        ),
        selected_reviewed_whole_transitions_sha256=(
            reviewed_whole_transitions_sha256
        ),
        selected_reviewed_frontier_count=len(reviewed_frontiers),
        selected_reviewed_frontiers_sha256=reviewed_frontiers_sha256,
        selected_reviewed_other_count=len(reviewed_other),
        selected_reviewed_other_sha256=reviewed_other_sha256,
        excluded_runtime_feature_count=len(PROFILE_EXCLUSIONS),
        proof_profile_sha256=manifest.proof_profile_sha256,
    )
    return replace(inventory, inventory_id=inventory.expected_inventory_id())


def validate_tcb_inventory(
    inventory: TCBInventory, manifest: RunManifest
) -> tuple[str, ...]:
    errors: list[str] = []
    if inventory.schema_version != TCB_INVENTORY_SCHEMA_VERSION:
        errors.append("TCB inventory schema changed")
    if inventory.inventory_id != inventory.expected_inventory_id():
        errors.append("TCB inventory id does not match its canonical payload")
    if inventory.run_id != manifest.run_id:
        errors.append("TCB inventory run id differs from run manifest")
    component_ids = tuple(item.component_id for item in inventory.components)
    if len(component_ids) != len(set(component_ids)):
        errors.append("TCB inventory contains duplicate component ids")
    if (
        inventory.selected_contracts_sha256
        != manifest.selected_contracts_sha256
    ):
        errors.append("TCB inventory selected contracts differ from run manifest")
    if (
        inventory.selected_trusted_contract_count
        + inventory.selected_derived_contract_count
        != inventory.selected_contract_count
    ):
        errors.append("TCB trusted/derived contract partition is inconsistent")
    if (
        inventory.selected_reviewed_helper_contract_count
        + inventory.selected_reviewed_whole_transition_count
        + inventory.selected_reviewed_frontier_count
        + inventory.selected_reviewed_other_count
        != inventory.selected_trusted_contract_count
    ):
        errors.append("TCB reviewed authority partition is inconsistent")
    if inventory.proof_profile_sha256 != manifest.proof_profile_sha256:
        errors.append("TCB inventory proof profile differs from run manifest")
    for component in inventory.components:
        digest = component.content_sha256
        if digest != "unavailable" and (
            len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest)
        ):
            errors.append(
                f"TCB component has invalid content hash: {component.component_id}"
            )
    return tuple(errors)
