"""Executable adversarial evaluation for specialization-template admission.

This is a pre-kernel, fail-closed experiment.  A mutant is *admitted* only
when structural matching succeeds and the proof plan has all contracts needed
to proceed to code generation/kernel checking.  Admission is deliberately not
reported as a proof.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable

from ..extractor import analyze_cpython, extract_from_session
from ..installations import build_installation_report
from ..subscript_getitem_construction import (
    build_subscript_getitem_construction_report,
)
from ..version_invalidation import build_version_invalidation_report
from ..versioned_property import build_versioned_property_report
from . import (
    build_proof_plan,
    generic_operation_evidence,
    getitem_construction_evidence,
    load_attr_construction_evidence,
    match_rule,
)
from .evidence import ConstructionEvidence, GenericOperationEvidence
from .manifest import canonical_json, sha256_text
from .schema import MatchStatus, ProofStatus, TrustStatus


MUTATION_EVALUATION_SCHEMA_VERSION = 1


class MutationEvaluationError(RuntimeError):
    pass


@dataclass(frozen=True)
class _Inputs:
    rule: object
    generic: GenericOperationEvidence | None = None
    construction: ConstructionEvidence | None = None


@dataclass(frozen=True)
class _Mutation:
    mutation_id: str
    family: str
    mutation_kind: str
    safety_barrier: str
    description: str
    original: _Inputs
    mutant: _Inputs


def _identity(record: dict[str, object]) -> str:
    payload = dict(record)
    payload.pop("evaluation_id", None)
    return sha256_text(canonical_json(payload))


def _admission(inputs: _Inputs) -> dict[str, object]:
    try:
        plan = build_proof_plan(
            inputs.rule,  # type: ignore[arg-type]
            generic_evidence=inputs.generic,
            construction_evidence=inputs.construction,
        )
    except (TypeError, ValueError) as error:
        return {
            "admitted": False,
            "match_status": "exception",
            "proof_status": "not-run",
            "trust_status": "not-applicable",
            "template_id": None,
            "diagnostics": [str(error)],
        }
    admitted = (
        plan.match_status is MatchStatus.UNIQUE
        and plan.proof_status is ProofStatus.OPEN
        and plan.trust_status is TrustStatus.CONTRACTS_USED
        and plan.positive_proof_binding is not None
    )
    return {
        "admitted": admitted,
        "match_status": str(plan.match_status),
        "proof_status": str(plan.proof_status),
        "trust_status": str(plan.trust_status),
        "template_id": plan.template_id,
        "diagnostics": list(plan.diagnostics),
    }


def _name_only_admission(mutation: _Mutation) -> dict[str, object]:
    """Ablation: route solely by the unchanged opcode spelling."""

    control = _admission(mutation.original)
    admitted = bool(control["admitted"]) and (
        mutation.original.rule.name == mutation.mutant.rule.name
    )
    return {
        "applicable": True,
        "admitted": admitted,
        "reason": "opcode spelling routes to the original admitted template",
    }


def _no_provenance_admission(
    mutation: _Mutation, baseline: dict[str, object]
) -> dict[str, object]:
    """Ablation: construction facts are not rebound to the mutated input."""

    applicable = mutation.safety_barrier == "construction-provenance"
    result = _admission(
        _Inputs(
            rule=mutation.mutant.rule,
            generic=mutation.mutant.generic,
            construction=mutation.original.construction,
        )
    ) if applicable else baseline
    return {
        "applicable": applicable,
        "admitted": bool(result["admitted"]),
        "reason": (
            "original construction evidence was reused without rebinding"
            if applicable
            else "mutation does not target construction provenance"
        ),
    }


def _no_contract_lint_admission(
    mutation: _Mutation, baseline: dict[str, object]
) -> dict[str, object]:
    """Ablation: a structural match is accepted despite a missing contract."""

    applicable = mutation.safety_barrier == "trusted-contract-lint"
    admitted = bool(baseline["admitted"])
    if applicable:
        result = match_rule(
            mutation.mutant.rule,  # type: ignore[arg-type]
            mutation.mutant.generic,
            construction_evidence=mutation.mutant.construction,
        )
        admitted = result.status is MatchStatus.UNIQUE
    return {
        "applicable": applicable,
        "admitted": admitted,
        "reason": (
            "unique structural match accepted without contract requirements"
            if applicable
            else "mutation does not target a trusted contract"
        ),
    }


def _mutations(cpython_root: Path) -> tuple[_Mutation, ...]:
    session = analyze_cpython(cpython_root)
    installations = build_installation_report(cpython_root)

    add = extract_from_session(session, "BINARY_OP_ADD_INT")
    add_generic = generic_operation_evidence(add, installations)
    add_inputs = _Inputs(add, generic=add_generic)
    add_guard = replace(
        add.guards[0],
        predicate="PyLong_Check",
        condition=add.guards[0].condition.replace(
            "_PyLong_CheckExactAndCompact", "PyLong_Check"
        ),
    )
    add_guard_mutant = replace(
        add, guards=(add_guard,) + add.guards[1:]
    )
    add_helper_mutant = replace(
        add,
        fast_action=replace(
            add.fast_action,
            body=add.fast_action.body.replace(
                "_PyCompactLong_Add", "_PyCompactLong_Subtract"
            ),
            helper="_PyCompactLong_Subtract",
            semantic_operation="subtract",
            trusted_contract="trusted:_PyCompactLong_Subtract",
        ),
    )
    add_contract_mutant = replace(
        add,
        fast_action=replace(add.fast_action, trusted_contract=""),
    )

    getitem = extract_from_session(session, "BINARY_OP_SUBSCR_GETITEM")
    getitem_generic = generic_operation_evidence(getitem, installations)
    getitem_report = build_subscript_getitem_construction_report(
        cpython_root, getitem.name
    )
    getitem_evidence = getitem_construction_evidence(getitem, getitem_report)
    getitem_inputs = _Inputs(getitem, getitem_generic, getitem_evidence)
    getitem_guard = replace(
        getitem.guards[3],
        condition=getitem.guards[3].condition.replace("!=", "=="),
    )
    getitem_guard_mutant = replace(
        getitem,
        guards=getitem.guards[:3] + (getitem_guard,) + getitem.guards[4:],
    )
    getitem_action_mutant = replace(
        getitem,
        fast_action=replace(
            getitem.fast_action,
            body=getitem.fast_action.body.replace(
                "FT_ATOMIC_LOAD_PTR_ACQUIRE", "MUTATED_POINTER_LOAD"
            ),
        ),
    )
    getitem_contract_mutant = replace(
        getitem,
        fast_action=replace(getitem.fast_action, trusted_contract=""),
    )
    getitem_provenance_mutant = replace(
        getitem_evidence, producer_consumer_protocol="pointer-without-version"
    )

    load_attr = extract_from_session(session, "LOAD_ATTR_WITH_HINT")
    load_attr_report = build_versioned_property_report(cpython_root)
    invalidation = build_version_invalidation_report(cpython_root)
    load_attr_evidence = load_attr_construction_evidence(
        load_attr, load_attr_report, invalidation
    )
    load_attr_inputs = _Inputs(load_attr, construction=load_attr_evidence)
    load_attr_guard = replace(
        load_attr.guards[0],
        condition=load_attr.guards[0].condition.replace("!=", "=="),
    )
    load_attr_guard_mutant = replace(
        load_attr, guards=(load_attr_guard,) + load_attr.guards[1:]
    )
    load_attr_action_mutant = replace(
        load_attr,
        fast_action=replace(
            load_attr.fast_action,
            body=load_attr.fast_action.body.replace(
                "DK_UNICODE_ENTRIES", "MUTATED_ENTRY_LAYOUT"
            ),
        ),
    )
    load_attr_contract_mutant = replace(
        load_attr,
        fast_action=replace(load_attr.fast_action, trusted_contract=""),
    )
    load_attr_provenance_mutant = replace(
        load_attr_evidence, stability_protocol="numeric-version-only"
    )

    def case(
        mutation_id: str,
        family: str,
        mutation_kind: str,
        barrier: str,
        description: str,
        original: _Inputs,
        *,
        rule: object | None = None,
        construction: ConstructionEvidence | None = None,
    ) -> _Mutation:
        return _Mutation(
            mutation_id,
            family,
            mutation_kind,
            barrier,
            description,
            original,
            _Inputs(
                rule=original.rule if rule is None else rule,
                generic=original.generic,
                construction=(
                    original.construction
                    if construction is None
                    else construction
                ),
            ),
        )

    return (
        case("add-int-weaken-exact-guard", "pure-binary", "guard", "structural-matcher", "replace the exact-and-compact right guard with PyLong_Check", add_inputs, rule=add_guard_mutant),
        case("add-int-swap-helper", "pure-binary", "action", "structural-matcher", "replace _PyCompactLong_Add with _PyCompactLong_Subtract", add_inputs, rule=add_helper_mutant),
        case("add-int-delete-contract", "pure-binary", "contract", "trusted-contract-lint", "delete the compact-long helper contract", add_inputs, rule=add_contract_mutant),
        case("getitem-invert-version-guard", "hybrid-getitem", "guard", "structural-matcher", "invert the cached function-version comparison", getitem_inputs, rule=getitem_guard_mutant),
        case("getitem-change-pointer-load", "hybrid-getitem", "action", "structural-matcher", "replace the acquire pointer load primitive", getitem_inputs, rule=getitem_action_mutant),
        case("getitem-drop-version-provenance", "hybrid-getitem", "evidence", "construction-provenance", "remove the pointer/version producer-consumer protocol", getitem_inputs, construction=getitem_provenance_mutant),
        case("getitem-delete-contract", "hybrid-getitem", "contract", "trusted-contract-lint", "delete the macro trusted contract", getitem_inputs, rule=getitem_contract_mutant),
        case("load-attr-invert-type-version-guard", "load-attr-direct", "guard", "structural-matcher", "invert the type-version comparison", load_attr_inputs, rule=load_attr_guard_mutant),
        case("load-attr-change-entry-layout", "load-attr-direct", "action", "structural-matcher", "replace DK_UNICODE_ENTRIES in the fast action", load_attr_inputs, rule=load_attr_action_mutant),
        case("load-attr-drop-invalidation-provenance", "load-attr-direct", "evidence", "construction-provenance", "replace recursive invalidation evidence with a numeric-only protocol", load_attr_inputs, construction=load_attr_provenance_mutant),
        case("load-attr-delete-contract", "load-attr-direct", "contract", "trusted-contract-lint", "delete the LOAD_ATTR uop trusted contract", load_attr_inputs, rule=load_attr_contract_mutant),
    )


def build_mutation_evaluation(cpython_root: Path) -> dict[str, object]:
    mutations = _mutations(cpython_root.resolve())
    controls: dict[str, dict[str, object]] = {}
    rows: list[dict[str, object]] = []
    for mutation in mutations:
        control = controls.setdefault(mutation.family, _admission(mutation.original))
        if not control["admitted"]:
            raise MutationEvaluationError(
                f"valid control is not admitted for {mutation.family}"
            )
        baseline = _admission(mutation.mutant)
        ablations = {
            "name_only_matching": _name_only_admission(mutation),
            "construction_provenance_omitted": _no_provenance_admission(
                mutation, baseline
            ),
            "trusted_contract_lint_omitted": _no_contract_lint_admission(
                mutation, baseline
            ),
        }
        rows.append(
            {
                "mutation_id": mutation.mutation_id,
                "family": mutation.family,
                "opcode": mutation.original.rule.name,
                "mutation_kind": mutation.mutation_kind,
                "targeted_safety_barrier": mutation.safety_barrier,
                "description": mutation.description,
                "baseline": baseline,
                "ablations": ablations,
            }
        )
    baseline_false_acceptance = sum(bool(row["baseline"]["admitted"]) for row in rows)  # type: ignore[index]
    if baseline_false_acceptance:
        raise MutationEvaluationError(
            f"baseline admitted {baseline_false_acceptance} adversarial mutants"
        )
    ablation_metrics: dict[str, object] = {}
    for policy in (
        "name_only_matching",
        "construction_provenance_omitted",
        "trusted_contract_lint_omitted",
    ):
        applicable = [
            row["ablations"][policy]  # type: ignore[index]
            for row in rows
            if row["ablations"][policy]["applicable"]  # type: ignore[index]
        ]
        ablation_metrics[policy] = {
            "applicable_mutants": len(applicable),
            "false_acceptances": sum(bool(value["admitted"]) for value in applicable),
            "false_acceptance_rate": (
                sum(bool(value["admitted"]) for value in applicable) / len(applicable)
                if applicable
                else None
            ),
        }
    first = mutations[0].original.rule.source
    report: dict[str, object] = {
        "schema_version": MUTATION_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "source_version": first.cpython_version,
        "source_commit": first.commit,
        "mutation_model": {
            "scope": "pre-kernel template admission",
            "admission_definition": "unique structural match plus complete trusted contracts and a positive proof binding",
            "non_claim": "admission is not a Rocq proof; kernel acceptance remains mandatory",
        },
        "valid_controls": controls,
        "mutant_count": len(rows),
        "baseline": {
            "rejected_mutants": len(rows) - baseline_false_acceptance,
            "false_acceptances": baseline_false_acceptance,
            "false_acceptance_rate": baseline_false_acceptance / len(rows),
        },
        "ablations": ablation_metrics,
        "cases": rows,
    }
    report["evaluation_id"] = _identity(report)
    return report


def validate_mutation_evaluation(report: dict[str, object]) -> None:
    if report.get("schema_version") != MUTATION_EVALUATION_SCHEMA_VERSION:
        raise MutationEvaluationError("unsupported mutation-evaluation schema")
    if report.get("evaluation_id") != _identity(report):
        raise MutationEvaluationError("mutation-evaluation identity mismatch")
    cases = report.get("cases")
    if not isinstance(cases, list) or report.get("mutant_count") != len(cases):
        raise MutationEvaluationError("mutation-evaluation case count mismatch")
    baseline = report.get("baseline")
    if not isinstance(baseline, dict):
        raise MutationEvaluationError("mutation-evaluation baseline is missing")
    false_acceptances = sum(
        bool(case.get("baseline", {}).get("admitted"))
        for case in cases
        if isinstance(case, dict) and isinstance(case.get("baseline"), dict)
    )
    if false_acceptances != baseline.get("false_acceptances"):
        raise MutationEvaluationError(
            "mutation-evaluation baseline metric does not match cases"
        )
    ablations = report.get("ablations")
    if not isinstance(ablations, dict) or set(ablations) != {
        "name_only_matching",
        "construction_provenance_omitted",
        "trusted_contract_lint_omitted",
    }:
        raise MutationEvaluationError("mutation-evaluation ablations are incomplete")
