"""Fail-closed inventory for reusable specialization soundness theorems.

The structural matcher decides *which* template applies.  This module records
the independently checked theorem that justifies turning a generated
``ProofObligations`` certificate into a refinement result.  A template match
without an inventory entry, or generated Rocq that does not instantiate the
recorded certificate/theorem, is never eligible for ``proved``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import re
from typing import Mapping

from .manifest import canonical_json, sha256_file, sha256_text
from .registry import registered_templates
from .schema import ProofClaimKind


TEMPLATE_SOUNDNESS_SCHEMA_VERSION = 1


class TemplateSoundnessError(ValueError):
    pass


class SoundnessKind(str, Enum):
    GENERIC_OBLIGATION_LIFTING = "generic-obligation-lifting"
    STRUCTURAL_PARAMETERIZED = "structural-parameterized"
    GENERATED_REFUTATION = "generated-refutation"


@dataclass(frozen=True)
class TemplateSoundness:
    schema_version: int
    template_id: str
    claim_kind: ProofClaimKind
    soundness_kind: SoundnessKind
    theorem_source: str | None
    theorem_name: str | None
    certificate_kind: str
    generated_markers: tuple[str, ...]
    dependency_kernel_artifact: str | None

    def source_sha256(self, project_root: Path) -> str | None:
        if self.theorem_source is None:
            return None
        path = project_root / self.theorem_source
        return sha256_file(path) if path.is_file() else None


_GENERIC_SOURCE = "sequential/cpython_common/Specialization.v"
_GENERIC_THEOREM = "CPythonSpecialization.conditional_contextual_refinement"
_GENERIC_KERNEL = "sequential/cpython_common/Specialization.vo"


def _entry_for(template_id: str, claim_kind: ProofClaimKind) -> TemplateSoundness:
    if claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.GENERATED_REFUTATION,
            theorem_source=None,
            theorem_name=None,
            certificate_kind="FailureWitnessBinding",
            generated_markers=("Theorem extracted_failure_region",),
            dependency_kernel_artifact=None,
        )
    if template_id == "pure.exact-compact-int-binary.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/PureBinaryTemplate.v",
            theorem_name=(
                "CompactIntBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="CompactIntBinaryTemplate.Instance",
            generated_markers=(
                "CompactIntBinaryTemplate.Instance",
                "CompactIntBinaryTemplate.guarded_refinement",
                "CompactIntBinaryTemplate.proof_obligations",
                "CompactIntBinaryTemplate.conditional_contextual_refinement",
                "CompactIntBinaryTemplate.dispatch_matches_generic",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/PureBinaryTemplate.vo"
            ),
        )
    if template_id == "pure.exact-int-consuming-binary.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/PureBinaryTemplate.v",
            theorem_name=(
                "ExactIntBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="ExactIntBinaryTemplate.Instance",
            generated_markers=(
                "ExactIntBinaryTemplate.Instance",
                "ExactIntBinaryTemplate.guarded_refinement",
                "ExactIntBinaryTemplate.proof_obligations",
                "ExactIntBinaryTemplate.conditional_contextual_refinement",
                "ExactIntBinaryTemplate.dispatch_matches_generic",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/PureBinaryTemplate.vo"
            ),
        )
    if template_id in {
        "pure.exact-float-binary.v1",
        "pure.exact-float-consuming-binary.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/FloatBinaryTemplate.v",
            theorem_name=(
                "ExactFloatBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="ExactFloatBinaryTemplate.Instance",
            generated_markers=(
                "ExactFloatBinaryTemplate.Instance",
                "ExactFloatBinaryTemplate.guarded_refinement",
                "ExactFloatBinaryTemplate.proof_obligations",
                "ExactFloatBinaryTemplate.conditional_contextual_refinement",
                "ExactFloatBinaryTemplate.dispatch_matches_generic",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/FloatBinaryTemplate.vo"
            ),
        )
    if template_id in {
        "comparison.exact-value.v1",
        "comparison.exact-value-consuming.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_compare_op/CompareOp.v",
            theorem_name="CPythonCompareOp.dispatch_matches_generic",
            certificate_kind="CPythonCompareOp.CertifiedInput",
            generated_markers=(
                "compare_guard_sufficient",
                "compare_refinement",
                "compare_deopt_preservation",
                "dispatch_matches_generic",
            ),
            dependency_kernel_artifact="sequential/cpython_compare_op/CompareOp.vo",
        )
    return TemplateSoundness(
        schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        template_id=template_id,
        claim_kind=claim_kind,
        soundness_kind=SoundnessKind.GENERIC_OBLIGATION_LIFTING,
        theorem_source=_GENERIC_SOURCE,
        theorem_name=_GENERIC_THEOREM,
        certificate_kind="CPythonSpecialization.ProofObligations",
        generated_markers=(
            "CPythonSpecialization.ProofObligations",
            "CPythonSpecialization.conditional_contextual_refinement",
        ),
        dependency_kernel_artifact=_GENERIC_KERNEL,
    )


def template_soundness_inventory() -> tuple[TemplateSoundness, ...]:
    return tuple(
        _entry_for(template.template_id, template.claim_kind)
        for template in registered_templates()
    )


def _report_entry(
    entry: TemplateSoundness, project_root: Path
) -> dict[str, object]:
    try:
        validate_template_soundness_entry(entry.template_id, project_root)
    except TemplateSoundnessError as error:
        validation_status = "invalid"
        validation_error: str | None = str(error)
    else:
        validation_status = "valid"
        validation_error = None
    return {
        "schema_version": entry.schema_version,
        "template_id": entry.template_id,
        "claim_kind": entry.claim_kind.value,
        "soundness_kind": entry.soundness_kind.value,
        "theorem_source": entry.theorem_source,
        "theorem_source_sha256": entry.source_sha256(project_root),
        "theorem_name": entry.theorem_name,
        "certificate_kind": entry.certificate_kind,
        "generated_markers": list(entry.generated_markers),
        "dependency_kernel_artifact": entry.dependency_kernel_artifact,
        "validation_status": validation_status,
        "validation_error": validation_error,
    }


def template_soundness_report(project_root: Path) -> dict[str, object]:
    """Build the canonical reusable-theorem inventory for a proof run."""

    project_root = project_root.resolve()
    _validate_inventory_shape()
    payload: dict[str, object] = {
        "schema_version": TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        "entries": [
            _report_entry(entry, project_root)
            for entry in template_soundness_inventory()
        ],
    }
    return {
        **payload,
        "report_id": sha256_text(canonical_json(payload)),
    }


def validate_template_soundness_report(
    report: Mapping[str, object], project_root: Path
) -> None:
    """Fail closed if a recorded theorem inventory differs from the TCB."""

    expected = template_soundness_report(project_root)
    if dict(report) != expected:
        raise TemplateSoundnessError(
            "template soundness report differs from the registered theorems"
        )


def soundness_for(template_id: str) -> TemplateSoundness:
    matches = tuple(
        entry
        for entry in template_soundness_inventory()
        if entry.template_id == template_id
    )
    if len(matches) != 1:
        raise TemplateSoundnessError(
            f"template soundness theorem is not uniquely registered: {template_id}"
        )
    return matches[0]


def _theorem_declared(source: str, qualified_name: str) -> bool:
    theorem = qualified_name.rpartition(".")[-1]
    return re.search(
        rf"\b(?:Theorem|Lemma)\s+{re.escape(theorem)}\s*:", source
    ) is not None


def _validate_inventory_shape() -> None:
    templates = registered_templates()
    entries = template_soundness_inventory()
    template_ids = tuple(template.template_id for template in templates)
    entry_ids = tuple(entry.template_id for entry in entries)
    if len(template_ids) != len(set(template_ids)):
        raise TemplateSoundnessError("template registry contains duplicate ids")
    if len(entry_ids) != len(set(entry_ids)):
        raise TemplateSoundnessError("soundness inventory contains duplicate ids")
    if set(entry_ids) != set(template_ids):
        missing = sorted(set(template_ids) - set(entry_ids))
        extra = sorted(set(entry_ids) - set(template_ids))
        raise TemplateSoundnessError(
            f"soundness inventory mismatch; missing={missing}, extra={extra}"
        )
    for template, entry in zip(templates, entries, strict=True):
        if entry.schema_version != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
            raise TemplateSoundnessError(
                f"{entry.template_id}: unsupported soundness schema"
            )
        if entry.claim_kind is not template.claim_kind:
            raise TemplateSoundnessError(
                f"{entry.template_id}: claim kind differs from template"
            )


def validate_template_soundness_entry(
    template_id: str, project_root: Path
) -> TemplateSoundness:
    """Validate only the theorem consumed by one selected template."""

    _validate_inventory_shape()
    entry = soundness_for(template_id)
    project_root = project_root.resolve()
    if entry.schema_version != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
        raise TemplateSoundnessError(
            f"{entry.template_id}: unsupported soundness schema"
        )
    template = next(
        template
        for template in registered_templates()
        if template.template_id == template_id
    )
    if entry.claim_kind is not template.claim_kind:
        raise TemplateSoundnessError(
            f"{entry.template_id}: claim kind differs from template"
        )
    if entry.theorem_source is None:
        if entry.theorem_name is not None or entry.dependency_kernel_artifact is not None:
            raise TemplateSoundnessError(
                f"{entry.template_id}: partial theorem dependency"
            )
        return entry
    if entry.theorem_name is None or entry.dependency_kernel_artifact is None:
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source lacks theorem/kernel identity"
        )
    path = project_root / entry.theorem_source
    if not path.is_file():
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source is missing: {entry.theorem_source}"
        )
    source = path.read_text()
    if not _theorem_declared(source, entry.theorem_name):
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem is not declared: {entry.theorem_name}"
        )
    digest = entry.source_sha256(project_root)
    if digest is None or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source hash is invalid"
        )
    return entry


def validate_template_soundness_inventory(project_root: Path) -> None:
    _validate_inventory_shape()
    for entry in template_soundness_inventory():
        validate_template_soundness_entry(entry.template_id, project_root)


def validate_generated_template_instantiation(
    template_id: str,
    generated_source: str,
    *,
    project_root: Path,
) -> TemplateSoundness:
    entry = validate_template_soundness_entry(template_id, project_root)
    missing = tuple(
        marker for marker in entry.generated_markers if marker not in generated_source
    )
    if missing:
        raise TemplateSoundnessError(
            f"{template_id}: generated proof omits soundness dependency: "
            + ", ".join(missing)
        )
    return entry
