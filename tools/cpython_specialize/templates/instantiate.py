from __future__ import annotations

from pathlib import Path

from ..compact_long_c_verification import CompactLongCVerificationReport
from ..ir import SpecializationRule
from ..installations import InstallationReport
from ..rocq_codegen import CodegenError, generate_template_rocq
from .contracts import requirements_for
from .evidence import (
    ComparisonEvidence,
    GenericOperationEvidence,
    ConstructionEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    SubscriptEvidence,
)
from .matcher import match_rule
from .pipeline import template_by_id
from .schema import MatchStatus
from .template_soundness import (
    TemplateSoundnessError,
    validate_generated_template_instantiation,
)


def instantiate_rocq(
    rule: SpecializationRule,
    generic_evidence: GenericOperationEvidence | None = None,
    installation_report: InstallationReport | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
    fact_provenance_sha256: str | None = None,
    c_helper_verification: CompactLongCVerificationReport | None = None,
) -> str:
    result = match_rule(
        rule,
        generic_evidence,
        unpack_evidence=unpack_evidence,
        truth_evidence=truth_evidence,
        comparison_evidence=comparison_evidence,
        subscript_evidence=subscript_evidence,
        construction_evidence=construction_evidence,
    )
    if result.status is not MatchStatus.UNIQUE or result.selected_template is None:
        reasons = "; ".join(
            f"{item.template_id}: {item.reason}" for item in result.rejections
        )
        raise CodegenError(
            f"no unique proof template for {rule.name} ({result.status}): {reasons}"
        )
    template = template_by_id(result.selected_template)
    try:
        requirements_for(
            template,
            rule,
            construction_evidence,
            c_helper_verification=c_helper_verification,
        )
    except ValueError as error:
        raise CodegenError(f"unresolved trusted contract: {error}") from error
    generated = generate_template_rocq(
        rule,
        template.proof_backend,
        installation_report,
        installation_provenance=(
            truth_evidence.installation_locations
            if truth_evidence is not None
            else (
                comparison_evidence.installation_locations
                if comparison_evidence is not None
                else (
                    subscript_evidence.installation_locations
                    if subscript_evidence is not None
                    else (
                        construction_evidence.installation_locations
                        if construction_evidence is not None
                        else None
                    )
                )
            )
        ),
        fact_provenance_sha256=fact_provenance_sha256,
    )
    try:
        validate_generated_template_instantiation(
            template.template_id,
            generated,
            project_root=Path(__file__).resolve().parents[3],
        )
    except TemplateSoundnessError as error:
        raise CodegenError(f"unresolved template soundness: {error}") from error
    return generated
