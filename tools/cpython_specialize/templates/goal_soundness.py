"""Kernel-facing inventory for name-independent proof composition schemas."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from .manifest import sha256_file
from .proof_synthesis import (
    CONDITIONAL_DISPATCH_SCHEMA,
    CONDITIONAL_DISPATCH_THEOREM,
    OBSERVATION_REFUTATION_SCHEMA,
    OBSERVATION_REFUTATION_THEOREM,
    validate_goal,
)
from .schema import GoalDirectedProof, GoalSynthesisStatus, ProofClaimKind


GOAL_SOUNDNESS_SCHEMA_VERSION = 1


class GoalSoundnessError(ValueError):
    pass


@dataclass(frozen=True)
class GoalSoundness:
    schema_version: int
    proof_schema_id: str
    claim_kind: ProofClaimKind
    theorem_source: str
    theorem_name: str
    dependency_kernel_artifact: str

    def source_sha256(self, project_root: Path) -> str:
        return sha256_file(project_root / self.theorem_source)


GOAL_SOUNDNESS_INVENTORY = (
    GoalSoundness(
        schema_version=GOAL_SOUNDNESS_SCHEMA_VERSION,
        proof_schema_id=CONDITIONAL_DISPATCH_SCHEMA,
        claim_kind=ProofClaimKind.REFINEMENT,
        theorem_source="sequential/cpython_common/Specialization.v",
        theorem_name=CONDITIONAL_DISPATCH_THEOREM,
        dependency_kernel_artifact="sequential/cpython_common/Specialization.vo",
    ),
    GoalSoundness(
        schema_version=GOAL_SOUNDNESS_SCHEMA_VERSION,
        proof_schema_id=OBSERVATION_REFUTATION_SCHEMA,
        claim_kind=ProofClaimKind.REFINEMENT_REFUTATION,
        theorem_source="sequential/cpython_common/Refutation.v",
        theorem_name=OBSERVATION_REFUTATION_THEOREM,
        dependency_kernel_artifact="sequential/cpython_common/Refutation.vo",
    ),
)


def soundness_for_goal(goal: GoalDirectedProof) -> GoalSoundness:
    errors = validate_goal(goal)
    if goal.status is not GoalSynthesisStatus.READY or errors:
        raise GoalSoundnessError(
            "goal is not ready: " + "; ".join((*goal.diagnostics, *errors))
        )
    matches = tuple(
        entry
        for entry in GOAL_SOUNDNESS_INVENTORY
        if entry.proof_schema_id == goal.proof_schema_id
        and entry.claim_kind is goal.claim_kind
        and entry.theorem_name == goal.composition_theorem
    )
    if len(matches) != 1:
        raise GoalSoundnessError("goal does not select one registered theorem")
    return matches[0]


def validate_goal_soundness_entry(
    goal: GoalDirectedProof, project_root: Path
) -> GoalSoundness:
    entry = soundness_for_goal(goal)
    source_path = project_root.resolve() / entry.theorem_source
    if not source_path.is_file():
        raise GoalSoundnessError(
            f"goal theorem source is missing: {entry.theorem_source}"
        )
    theorem = entry.theorem_name.rpartition(".")[-1]
    if re.search(
        rf"\b(?:Theorem|Lemma)\s+{re.escape(theorem)}\s*:",
        source_path.read_text(),
    ) is None:
        raise GoalSoundnessError(
            f"goal theorem is not declared: {entry.theorem_name}"
        )
    digest = entry.source_sha256(project_root.resolve())
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise GoalSoundnessError("goal theorem source hash is invalid")
    return entry


def validate_generated_goal_composition(
    goal: GoalDirectedProof,
    generated_source: str,
    *,
    project_root: Path,
) -> GoalSoundness:
    """Bind generated evidence to the Effect-IR-selected common theorem."""

    entry = validate_goal_soundness_entry(goal, project_root)
    required = (
        f"(** proof-schema: {goal.proof_schema_id} *)",
        f"(** proof-goal-sha256: {goal.semantic_sha256} *)",
        "Definition extracted_goal_directed_composition :=",
        entry.theorem_name,
    )
    missing = tuple(marker for marker in required if marker not in generated_source)
    if missing:
        raise GoalSoundnessError(
            "generated proof omits goal-directed composition binding: "
            + ", ".join(missing)
        )
    if goal.claim_kind is ProofClaimKind.REFINEMENT:
        positive_markers = (
            "CPythonSpecialization.ProofObligations",
            "Definition extracted_proof_obligations",
            "contextual_refinement",
            "dispatch",
        )
        missing_positive = tuple(
            marker for marker in positive_markers if marker not in generated_source
        )
        if missing_positive:
            raise GoalSoundnessError(
                "positive extraction adapter does not assemble the common "
                "proof obligations: " + ", ".join(missing_positive)
            )
    elif "Theorem extracted_failure_region" not in generated_source:
        raise GoalSoundnessError(
            "refutation extraction adapter exposes no failure witness theorem"
        )
    return entry
