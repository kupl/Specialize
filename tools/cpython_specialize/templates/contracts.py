from __future__ import annotations

from dataclasses import dataclass
import re

from ..compact_long_c_verification import (
    CompactLongCVerificationReport,
    REMAINING_COMPACT_LONG_BOUNDARY,
)
from ..ir import SpecializationRule
from .evidence import ConstructionEvidence
from .families.truthiness import resolve_truthiness_composition
from .normalize import normalize_rule
from .schema import ContractPredicate, ContractRequirement, ExtractionAdapterSpec
from .structural_adapter_semantics import (
    StructuralProofBlueprint,
    structural_protocol_components,
    validate_structural_proof_blueprint,
)
from .direct_adapter_semantics import (
    DirectAdapterContract,
    validate_direct_adapter_contract,
)


@dataclass(frozen=True)
class ApprovedContract:
    contract_id: str
    semantic_boundary: str
    value_domain: str
    operation: str
    helper: str | None
    precondition: str
    postcondition: str
    provenance: str
    exclusions: tuple[str, ...]


PROFILE_EXCLUSIONS = (
    "reference-counting",
    "allocation-failure",
    "free-threaded-mode",
    "tracing-profiling",
    "tier2-jit",
    "signal-handling",
)


_VERSIONED_ID = re.compile(
    r"^(?P<stem>[a-z0-9][a-z0-9._-]*)\.v(?P<version>[1-9][0-9]*)$"
)


def _derived_contract_id(base_id: str, *role: str) -> str:
    """Derive a role-specific ID while retaining a terminal version suffix."""

    match = _VERSIONED_ID.fullmatch(base_id)
    if match is None or not role or any(
        re.fullmatch(r"[a-z0-9][a-z0-9_-]*", item) is None for item in role
    ):
        raise ValueError(f"cannot derive a versioned contract id from {base_id!r}")
    path = ".".join((match.group("stem"), *role))
    return f"{path}.v{match.group('version')}"


def _contract_id(template: ExtractionAdapterSpec, operation: str) -> str:
    if template.family == "TO_BOOL":
        return f"cpython.truthiness.{template.value_domain}.v1"
    if template.family == "UNPACK_SEQUENCE":
        suffix = (
            "two-tuple"
            if template.sequence_fixed_arity == 2
            else template.value_domain.removeprefix("exact-")
        )
        return f"cpython.unpack.{suffix}.v1"
    if template.value_domain == "exact-compact-int":
        return f"cpython.compact-long.{operation}.v1"
    if template.value_domain == "exact-int":
        return f"cpython.long.{operation}.v1"
    if template.helper_by_operation:
        return f"cpython.float-consume-inputs.{operation}.v1"
    return f"cpython.exact-float-direct.{operation}.v1"


def approved_contract(
    template: ExtractionAdapterSpec, rule: SpecializationRule
) -> ApprovedContract:
    operation = (
        "unpack"
        if template.family == "UNPACK_SEQUENCE"
        else (
            "truth-test"
            if template.family == "TO_BOOL"
            else (
                "compare"
                if template.family == "COMPARE_OP"
                else (
                    "subscript"
                    if template.proof_backend == "subscript-direct"
                    else rule.fast_action.semantic_operation
                )
            )
        )
    )
    if operation not in template.operations:
        raise ValueError(f"operation {operation!r} is outside {template.template_id}")
    contract_value_domain = template.value_domain
    if template.proof_backend == "subscript-direct":
        predicates = tuple(guard.predicate for guard in rule.guards)
        variants = tuple(
            variant
            for variant in template.subscript_variants
            if variant.guard_predicates == predicates
            and variant.action_input_arity == len(rule.fast_action.inputs)
            and variant.action_output_arity == len(rule.fast_action.outputs)
        )
        if len(variants) != 1:
            raise ValueError("subscript guards do not select one contract variant")
        variant = variants[0]
        contract_value_domain = variant.value_domain
        if rule.fast_action.helper is not None:
            raise ValueError("direct subscript unexpectedly acquired a helper annotation")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if variant.runtime_effects and variant.action_output_arity == 1:
            postcondition = (
                "implements the selected native helper's value-or-Python-exception "
                "outcome under the extracted consuming stack-reference protocol"
            )
        elif variant.runtime_effects:
            postcondition = (
                "implements the selected native helper's value-or-Python-exception "
                "outcome without popping operands on error"
            )
        else:
            postcondition = (
                "returns the indexed item or singleton character selected by the "
                "extracted bounds and representation guards"
            )
        precondition = (
            f"two operands in {variant.value_domain} satisfying every extracted guard"
        )
    elif template.family == "COMPARE_OP":
        if template.proof_backend == "comparison-exact-value-consuming":
            guard_predicates = tuple(guard.predicate for guard in rule.guards)
            variants = tuple(
                variant
                for variant in template.comparison_variants
                if guard_predicates == variant.consuming_guard_predicates
            )
        else:
            if len(rule.guards) != 2:
                raise ValueError("exact comparison requires two guards")
            predicates = {guard.predicate for guard in rule.guards}
            variants = tuple(
                variant
                for variant in template.comparison_variants
                if predicates == {variant.guard_predicate}
            )
        if len(variants) != 1:
            raise ValueError("comparison guards do not select one contract variant")
        variant = variants[0]
        contract_value_domain = variant.value_domain
        if rule.fast_action.helper is not None:
            raise ValueError("exact comparison unexpectedly acquired a helper")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        postcondition = (
            "returns a built-in bool equal to generic comparison under the "
            f"{variant.selector_invariant} selector invariant"
        )
        precondition = (
            f"two {variant.value_domain} operands satisfying the extracted guards"
            + (
                "; the direct uop consumes both operands and produces one result"
                if template.proof_backend
                == "comparison-exact-value-consuming"
                else ""
            )
        )
    elif template.family == "TO_BOOL":
        if len(rule.guards) != 1:
            raise ValueError("exact-value truthiness requires one guard")
        composition = resolve_truthiness_composition(
            normalize_rule(rule), require_installation=False
        )
        if composition is None:
            raise ValueError("truthiness components do not form a valid contract")
        contract_value_domain = composition.guard_domain
        if rule.fast_action.helper != composition.action.source_helper:
            raise ValueError(
                f"truthiness helper {rule.fast_action.helper!r} differs from "
                f"{composition.action.source_helper!r}"
            )
        expected_source_contract = (
            f"trusted:{composition.action.source_helper}"
            if composition.action.source_helper is not None
            else f"trusted:uop:{rule.fast_action.uop}"
        )
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        postcondition = (
            "returns a built-in bool equal to the generic truth-test result"
        )
        precondition = (
            f"one {composition.guard_domain} operand satisfying the extracted "
            f"guard and {composition.stack.protocol} stack protocol"
        )
    elif template.family == "UNPACK_SEQUENCE":
        if rule.fast_action.helper is not None:
            raise ValueError("exact-sequence unpack cannot wrap a helper call")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        postcondition = (
            f"returns the {template.value_domain} items in generic unpack stack order"
        )
        precondition = (
            f"one {template.value_domain} operand satisfying the extracted arity guards"
        )
    elif template.value_domain in {"exact-compact-int", "exact-int"}:
        expected_helper = dict(template.helper_by_operation)[operation]
        if rule.fast_action.helper != expected_helper:
            raise ValueError(
                f"helper {rule.fast_action.helper!r} does not implement {operation!r}"
            )
        expected_source_contract = f"trusted:{expected_helper}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        postcondition = (
            f"returns an exact built-in int representing mathematical {operation}"
        )
        precondition = (
            f"two {template.value_domain} operands and successful result allocation"
        )
    elif template.helper_by_operation:
        expected_helper = dict(template.helper_by_operation)[operation]
        if rule.fast_action.helper != expected_helper:
            raise ValueError(
                f"helper {rule.fast_action.helper!r} does not implement {operation!r}"
            )
        expected_source_contract = f"trusted:{expected_helper}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        postcondition = (
            f"consumes two exact-float inputs and returns an exact float in the "
            f"abstract mathematical {operation} model"
        )
        precondition = (
            "two exact-float operands and successful result allocation; input "
            "ownership effects are excluded by the proof profile"
        )
    else:
        if rule.fast_action.helper is not None:
            raise ValueError("exact-float direct contract cannot wrap a helper call")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        postcondition = (
            f"returns an exact float in the abstract mathematical {operation} model"
        )
        precondition = (
            f"two {template.value_domain} operands and successful result allocation"
        )
    contract = ApprovedContract(
        contract_id=(
            f"cpython.truthiness.{contract_value_domain}.v1"
            if template.family == "TO_BOOL"
            else (
                f"cpython.comparison.{contract_value_domain}.v1"
                if template.family == "COMPARE_OP"
                else (
                    f"cpython.subscript.{variant.variant_id}.v1"
                    if template.proof_backend == "subscript-direct"
                    else _contract_id(template, operation)
                )
            )
        ),
        semantic_boundary=template.semantic_boundary,
        value_domain=contract_value_domain,
        operation=operation,
        helper=rule.fast_action.helper,
        precondition=precondition,
        postcondition=postcondition,
        provenance=(
            f"{rule.source.file}:{rule.fast_action.source_line}; "
            f"logical model selected by {template.template_id}"
        ),
        exclusions=PROFILE_EXCLUSIONS,
    )
    lint_contract(contract)
    return contract


def lint_contract(contract: ApprovedContract) -> None:
    if not contract.contract_id or not contract.provenance:
        raise ValueError("trusted contract requires a stable id and provenance")
    circular_terms = ("contextual_refinement", "specialized refines generic")
    lowered = contract.postcondition.lower()
    if any(term in lowered for term in circular_terms):
        raise ValueError("trusted contract may not assume the refinement conclusion")
    if "allocation-failure" not in contract.exclusions:
        raise ValueError("initial template contract must expose allocation exclusion")


_PURE_BINARY_CONTRACT_PREFIXES = (
    "cpython.compact-long.",
    "cpython.exact-float-direct.",
    "cpython.long.",
    "cpython.float-consume-inputs.",
)


def _pure_binary_predicates(
    contract: ApprovedContract,
) -> tuple[tuple[ContractPredicate, ...], tuple[ContractPredicate, ...]]:
    """Emit the typed subset reviewed by the independent contract catalog.

    Other hybrid contracts remain prose-only for now and are deliberately not
    given synthetic atoms.  Catalog migration can therefore be measured
    family by family instead of silently claiming typed coverage for them.
    """

    if not contract.contract_id.startswith(_PURE_BINARY_CONTRACT_PREFIXES):
        return (), ()
    result_domain = (
        "exact-float"
        if contract.value_domain == "exact-float"
        else "exact-int"
    )
    preconditions = (
        ContractPredicate("left", "python-value-domain", contract.value_domain),
        ContractPredicate("right", "python-value-domain", contract.value_domain),
        ContractPredicate("fast-expression", "binary-operation", contract.operation),
        ContractPredicate("result-allocation", "outcome", "success"),
    )
    postconditions = (
        ContractPredicate("result", "python-value-domain", result_domain),
        ContractPredicate("result", "denotes-binary-operation", contract.operation),
    )
    return preconditions, postconditions


def _truthiness_predicates(
    template: ExtractionAdapterSpec,
    rule: SpecializationRule,
) -> tuple[tuple[ContractPredicate, ...], tuple[ContractPredicate, ...]]:
    if template.family != "TO_BOOL":
        return (), ()
    composition = resolve_truthiness_composition(
        normalize_rule(rule), require_installation=False
    )
    if composition is None:
        raise ValueError("truthiness components do not form a typed contract")
    return (
        (
            ContractPredicate(
                "input", "python-value-domain", composition.guard_domain
            ),
            ContractPredicate(
                "fast-action", "semantic-operation", composition.action.semantic_id
            ),
            ContractPredicate(
                "stack", "net-transition", "replace-one-with-one"
            ),
        ),
        (
            ContractPredicate("result", "python-value-domain", "exact-bool"),
            ContractPredicate(
                "result", "denotes-generic-operation", "truth-test"
            ),
        ),
    )


def requirement_for(
    template: ExtractionAdapterSpec,
    rule: SpecializationRule,
    *,
    c_helper_verification: CompactLongCVerificationReport | None = None,
) -> ContractRequirement:
    contract = approved_contract(template, rule)
    if (
        template.value_domain == "exact-compact-int"
        and c_helper_verification is not None
    ):
        if contract.helper is None:
            raise ValueError("compact-long contract has no C helper")
        receipt = c_helper_verification.receipt_for(
            contract.helper, contract.operation
        )
        return ContractRequirement(
            contract_id=(
                f"cpython.compact-long-representation."
                f"{contract.operation}.v1"
            ),
            source_contract=REMAINING_COMPACT_LONG_BOUNDARY,
            semantic_boundary=(
                "compact-long-object-representation-allocation-and-null-exit"
            ),
            provenance=(
                f"{contract.provenance}; source-bound C verification receipt "
                f"{receipt.receipt_id}; {receipt.source_file}:"
                f"{receipt.source_start_line}-{receipt.source_end_line} "
                f"sha256={receipt.source_body_sha256}; Rocq theorems "
                f"{receipt.rocq_arithmetic_theorem}, "
                f"{receipt.rocq_no_overflow_theorem}; "
                f"{receipt.rocq_source} sha256={receipt.rocq_source_sha256}"
            ),
            exclusions=contract.exclusions,
            preconditions=(
                ContractPredicate(
                    "left", "python-value-domain", "exact-compact-int"
                ),
                ContractPredicate(
                    "right", "python-value-domain", "exact-compact-int"
                ),
                ContractPredicate(
                    "c-arithmetic",
                    "verification-status",
                    "source-bound-kernel-proved",
                ),
                ContractPredicate(
                    "c-arithmetic", "binary-operation", contract.operation
                ),
                ContractPredicate("result-allocation", "outcome", "success"),
            ),
            postconditions=(
                ContractPredicate("result", "python-value-domain", "exact-int"),
                ContractPredicate(
                    "result",
                    "denotes-verified-c-arithmetic",
                    contract.operation,
                ),
            ),
        )
    preconditions, postconditions = _pure_binary_predicates(contract)
    if template.family == "TO_BOOL":
        preconditions, postconditions = _truthiness_predicates(template, rule)
    return ContractRequirement(
        contract_id=contract.contract_id,
        source_contract=rule.fast_action.trusted_contract,
        semantic_boundary=contract.semantic_boundary,
        provenance=contract.provenance,
        exclusions=contract.exclusions,
        preconditions=preconditions,
        postconditions=postconditions,
    )


def requirements_for(
    template: ExtractionAdapterSpec,
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence | None = None,
    *,
    c_helper_verification: CompactLongCVerificationReport | None = None,
) -> tuple[ContractRequirement, ...]:
    if template.proof_backend == "load-const-producer-selected-stackref":
        if rule.fast_action.kind != "uop":
            raise ValueError("LOAD_CONST action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("LOAD_CONST contracts lack construction evidence")
        constructors = {
            "immortal-stackref": "PyStackRef_FromPyObjectImmortal",
            "mortal-stackref": "PyStackRef_FromPyObjectNewMortal",
        }
        variant = construction_evidence.variant_id
        constructor = constructors.get(variant)
        if (
            construction_evidence.evidence_kind != "load-const-installation"
            or constructor is None
            or construction_evidence.generic_operation != "load-constant"
            or len(construction_evidence.remaining_contracts) != 2
        ):
            raise ValueError("LOAD_CONST constructor contract registry is incomplete")
        expected_remaining = (
            "trusted:PyStackRef_FromPyObjectNew/value-observation",
            f"trusted:{constructor}/value-and-ownership-precondition",
        )
        if construction_evidence.remaining_contracts != expected_remaining:
            raise ValueError("LOAD_CONST constructor contract boundary changed")
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        return (
            ContractRequirement(
                contract_id="cpython.stackref.load-const-generic-value.v1",
                source_contract=expected_remaining[0],
                semantic_boundary="generic-stackref-constructor",
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            ),
            ContractRequirement(
                contract_id=f"cpython.stackref.load-const-{variant}.v1",
                source_contract=expected_source_contract,
                semantic_boundary="selected-stackref-constructor",
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            ),
        )
    if template.proof_backend == "load-super-attr-compiler-context":
        if rule.fast_action.kind != "uop":
            raise ValueError("LOAD_SUPER_ATTR action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("LOAD_SUPER_ATTR contracts lack construction evidence")
        expected_counts = {
            "plain-non-dunder-super-lookup": 2,
            "method-following-call-super-lookup": 3,
        }
        variant = construction_evidence.variant_id
        if (
            construction_evidence.evidence_kind
            != "load-super-attr-construction"
            or variant not in expected_counts
            or len(construction_evidence.remaining_contracts)
            != expected_counts[variant]
        ):
            raise ValueError("LOAD_SUPER_ATTR hybrid contract registry is incomplete")
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        hybrid_boundaries = [
            (
                "generic-direct-lookup-equivalence",
                construction_evidence.remaining_contracts[0],
            )
        ]
        if variant == "method-following-call-super-lookup":
            hybrid_boundaries.append(
                (
                    "method-following-call-context",
                    construction_evidence.remaining_contracts[1],
                )
            )
        hybrid_boundaries.append(
            (
                "super-protocol-profile-boundary",
                construction_evidence.remaining_contracts[-1],
            )
        )
        specs = (
            (
                "specialized-direct-super-step",
                "the extracted guarded direct lookup produces the recorded value, "
                "descriptor/call shape, Python exception, and operand cleanup",
                expected_source_contract,
            ),
            *(
                (boundary, postcondition, "")
                for boundary, postcondition in hybrid_boundaries
            ),
        )
        requirements = []
        for boundary, postcondition, source_contract in specs:
            approved = ApprovedContract(
                contract_id=f"cpython.load-super-attr.{variant}.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain=(
                    "super lookup value, descriptor/call events, and Python exception"
                ),
                operation=(
                    "super-attribute-lookup-with-descriptor-and-call-effects"
                ),
                helper=None,
                precondition=(
                    "source-derived global-super/arity/non-__class__ compiler gate, "
                    "low-bit encoding, installer selector, exact-super/type guards, "
                    "generic vectorcall/getattr route, and selected observation boundary"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS + ("c-stack-exhaustion",),
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        source_contract
                        or f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "truthiness-type-version-always-true":
        if rule.fast_action.kind != "macro":
            raise ValueError("always-true action is not an expanded macro")
        expected_source_contract = f"trusted:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("always-true contracts lack construction evidence")
        if (
            construction_evidence.evidence_kind
            != "to-bool-always-true-construction"
            or construction_evidence.variant_id not in {
                "validated-heap-type-always-true",
                "validated-heap-type-always-true-compact-consuming",
            }
            or len(construction_evidence.remaining_contracts) != 1
        ):
            raise ValueError("always-true hybrid contract registry is incomplete")
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        specs = (
            (
                "specialized-true-replacement-step",
                "the extracted guarded macro replaces its input with the built-in "
                "true value and closes the original input",
                expected_source_contract,
            ),
            (
                "type-version-truth-slot-stability",
                construction_evidence.remaining_contracts[0],
                "",
            ),
        )
        requirements = []
        for boundary, postcondition, source_contract in specs:
            approved = ApprovedContract(
                contract_id=f"cpython.truthiness.always-true.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain="validated heap type and built-in bool result",
                operation="truthiness-with-user-code-effects",
                helper=None,
                precondition=(
                    "source-derived absent truth slots, successful nonzero version "
                    "assignment, cache transport, runtime version equality, and "
                    "recursive type-version invalidation evidence"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        source_contract
                        or f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "binary-extend-descriptor-dispatch":
        if rule.fast_action.kind != "uop":
            raise ValueError("binary descriptor action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError(
                "binary descriptor contracts lack construction evidence"
            )
        from .families.binary_extend import (
            APPROVED_DESCRIPTOR_TABLE_SHA256,
            APPROVED_GUARD_ONLY_DESCRIPTOR_TABLE_SHA256,
        )

        approved_variants = {
            "approved-static-descriptor-dispatch":
                APPROVED_DESCRIPTOR_TABLE_SHA256,
            "approved-static-descriptor-dispatch-guard-only-consuming":
                APPROVED_GUARD_ONLY_DESCRIPTOR_TABLE_SHA256,
        }

        if (
            construction_evidence.evidence_kind
            != "binary-extend-construction"
            or approved_variants.get(construction_evidence.variant_id)
            != construction_evidence.semantic_digest
        ):
            raise ValueError("binary descriptor table is not approved")
        if len(construction_evidence.remaining_contracts) != 2:
            raise ValueError(
                "binary descriptor hybrid contract registry is incomplete"
            )
        digest = construction_evidence.semantic_digest
        retained_protocol = (
            construction_evidence.variant_id
            == "approved-static-descriptor-dispatch"
        )
        specs = [
            (
                "specialized-indirect-action-step",
                "the extracted guarded action calls the cached descriptor action, "
                + (
                    "preserves inputs on Python exception, validates recorded "
                    "result claims, and delegates cleanup to the macro"
                    if retained_protocol
                    else "consumes both operands before its recorded Python "
                    "exception edge and has no optimizer result claims"
                ),
                True,
            )
        ]
        specs.extend(
            (f"hybrid-source-boundary-{index}", postcondition, False)
            for index, postcondition in enumerate(
                construction_evidence.remaining_contracts, start=1
            )
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=(
                    "cpython.binary-extend."
                    f"{digest[:16]}.{boundary}.v1"
                ),
                semantic_boundary=boundary,
                value_domain="binary result and Python exception",
                operation="descriptor-dispatched-binary-operation",
                helper=None,
                precondition=(
                    "source-derived approved descriptor-table digest, ordered "
                    "oparg/guard selection protocol, cache pointer transport, "
                    "runtime guard recheck, and typed action/error/cleanup effects"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "unicode-add-exact":
        if rule.fast_action.kind != "uop":
            raise ValueError("unicode-add action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("unicode-add contracts lack construction evidence")
        variant = construction_evidence.variant_id
        expected_contract_counts = {
            "exact-string-concat-value": 2,
            "exact-string-inplace-store-observation": 3,
            "exact-string-concat-value-consuming": 2,
            "exact-string-inplace-store-observation-consuming": 3,
        }
        if (
            construction_evidence.evidence_kind != "unicode-add-construction"
            or variant not in expected_contract_counts
        ):
            raise ValueError("unknown unicode-add construction variant")
        if len(construction_evidence.remaining_contracts) != expected_contract_counts[variant]:
            raise ValueError("unicode-add hybrid contract registry is incomplete")

        specs = [
            (
                "specialized-unicode-step",
                "the extracted guarded action implements the selected exact-string "
                "concat or alias-aware append step with its recorded exception and "
                "cleanup behavior",
                True,
            )
        ]
        specs.extend(
            (f"hybrid-source-boundary-{index}", postcondition, False)
            for index, postcondition in enumerate(
                construction_evidence.remaining_contracts, start=1
            )
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=f"cpython.unicode-add.{variant}.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain="exact-string value, local alias observation, and Python exception",
                operation=(
                    construction_evidence.generic_operation
                    or "unicode-add-observation"
                ),
                helper=None,
                precondition=(
                    "source-derived same-type/exact-string installer route, runtime "
                    "guards, numeric/sequence dispatch join, typed error effect, and "
                    "the selected one- or two-instruction observation profile"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "contains-op-exact-container":
        if rule.fast_action.kind != "uop":
            raise ValueError("CONTAINS_OP action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("CONTAINS_OP contracts lack construction evidence")
        variant = construction_evidence.variant_id
        if (
            construction_evidence.evidence_kind != "contains-op-construction"
            or variant not in {
                "exact-dict-family-direct-membership",
                "exact-set-family-direct-membership",
            }
        ):
            raise ValueError("unknown CONTAINS_OP construction variant")
        if len(construction_evidence.remaining_contracts) != 2:
            raise ValueError("CONTAINS_OP hybrid contract registry is incomplete")

        specs = [
            (
                "specialized-membership-step",
                "the extracted guarded action invokes the selected direct "
                "membership helper, preserves Python exceptions, applies "
                "oparg inversion, and consumes its inputs",
                True,
            )
        ]
        specs.extend(
            (
                f"hybrid-source-boundary-{index}",
                postcondition,
                False,
            )
            for index, postcondition in enumerate(
                construction_evidence.remaining_contracts, start=1
            )
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=f"cpython.contains-op.{variant}.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain="exact-container membership and Python exception",
                operation=(
                    construction_evidence.generic_operation
                    or "membership-with-protocol-effects"
                ),
                helper=None,
                precondition=(
                    "source-derived exact-container selector, runtime guard, "
                    "sequence-slot/direct-helper join, typed error effect, "
                    "and selected observation profile"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "store-subscr-direct-mutation":
        if rule.fast_action.kind != "uop":
            raise ValueError("STORE_SUBSCR action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("STORE_SUBSCR contracts lack construction evidence")
        variant = construction_evidence.variant_id
        if (
            construction_evidence.evidence_kind != "store-subscr-construction"
            or variant not in {
                "exact-list-compact-index-mutation",
                "native-dict-store-slot-mutation",
            }
        ):
            raise ValueError("unknown STORE_SUBSCR construction variant")
        if len(construction_evidence.remaining_contracts) != 3:
            raise ValueError("STORE_SUBSCR hybrid contract registry is incomplete")

        specs = [
            (
                "specialized-container-mutation",
                "the extracted guarded action performs the selected direct list "
                "or dict mutation with the recorded exception behavior",
                True,
            )
        ]
        specs.extend(
            (
                f"hybrid-source-boundary-{index}",
                postcondition,
                False,
            )
            for index, postcondition in enumerate(
                construction_evidence.remaining_contracts, start=1
            )
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=(
                    f"cpython.store-subscr.{variant}.{boundary}.v1"
                ),
                semantic_boundary=boundary,
                value_domain="alias-visible guarded container mutation",
                operation=(
                    construction_evidence.generic_operation
                    or "alias-visible-item-assignment"
                ),
                helper=None,
                precondition=(
                    "source-derived installer route, exact container/index or "
                    "native dict-slot guards, typed mutation effects, and the "
                    "selected observation profile"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend in {
        "control-backward-transfer",
        "control-resume-check",
        "send-ordered-dispatch",
        "iterator-get-iter-ordered-marker",
        "iterator-for-iter-tagged-dispatch",
    }:
        expected_source_contract = (
            f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
            if rule.fast_action.kind == "macro"
            else f"trusted:uop:{rule.fast_action.uop}"
        )
        if rule.fast_action.kind not in {"macro", "uop"}:
            raise ValueError("control-transfer action kind is unsupported")
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("control-transfer contracts lack construction evidence")
        is_send = template.proof_backend == "send-ordered-dispatch"
        is_get_iter = (
            template.proof_backend == "iterator-get-iter-ordered-marker"
        )
        is_for_iter = (
            template.proof_backend == "iterator-for-iter-tagged-dispatch"
        )
        is_iterator = is_get_iter or is_for_iter
        expected_kind = (
            "ordered-send-construction"
            if is_send
            else (
                "ordered-get-iter-construction"
                if is_get_iter
                else (
                    "ordered-for-iter-construction"
                    if is_for_iter
                    else "control-transfer-construction"
                )
            )
        )
        allowed_variants = (
            {
                "generator-frame-entry",
                "virtual-indexed-send",
                "async-generator-asend",
            }
            if is_send else (
                {
                    "self-iterator-null-marker",
                    "virtual-iteritem-tagged-zero",
                }
                if is_get_iter else (
                    {
                        "tagged-list-direct-step",
                        "tagged-tuple-direct-step",
                        "null-range-direct-step",
                        "null-generator-frame-step",
                        "tagged-virtual-iteritem-step",
                    }
                    if is_for_iter else {
                        "backward-periodic-tier1",
                        "backward-periodic-jit",
                        "resume-maintenance-tier1",
                        "resume-maintenance-jit",
                    }
                )
            )
        )
        if (
            construction_evidence.evidence_kind != expected_kind
            or construction_evidence.variant_id not in allowed_variants
        ):
            raise ValueError("unknown control-transfer construction variant")
        if not construction_evidence.remaining_contracts:
            raise ValueError("control-transfer hybrid contract registry is incomplete")
        variant = construction_evidence.variant_id
        family_prefix = (
            "send" if is_send else ("iterator" if is_iterator else "control-flow")
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        source_boundary = (
            "specialized-send-action"
            if is_send
            else (
                "specialized-iterator-action"
                if is_iterator
                else "specialized-control-transfer-action"
            )
        )
        source_postcondition = (
            "implements the extracted guarded SEND frame, virtual, or async "
            "transition with the recorded return and Python-exception effects"
            if is_send
            else (
                "implements the extracted GET_ITER marker production or "
                "FOR_ITER next/exhaustion transition with the recorded "
                "deopt and Python-exception effects"
                if is_iterator
                else "implements the extracted periodic jump or guarded RESUME "
                "transition with the recorded deopt, exception, and JIT effects"
            )
        )
        specs = [(source_boundary, source_postcondition, True)]
        specs.extend(
            (
                f"hybrid-source-boundary-{index}",
                postcondition,
                False,
            )
            for index, postcondition in enumerate(
                construction_evidence.remaining_contracts, start=1
            )
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=(
                    f"cpython.{family_prefix}.{variant}.{boundary}.v1"
                ),
                semantic_boundary=boundary,
                value_domain=(
                    "source-constructed SEND stack/resumption state"
                    if is_send
                    else (
                        "source-constructed iterator marker and state"
                        if is_iterator
                        else "source-constructed bytecode control state"
                    )
                ),
                operation=(
                    construction_evidence.generic_operation
                    or "conditional-control-transfer"
                ),
                helper=None,
                precondition=(
                    "source-derived installer route, runtime guards, typed "
                    "control effects, and selected observation profile"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "call-fixed-purpose-observable":
        if rule.fast_action.kind != "uop":
            raise ValueError("observable fixed-purpose CALL action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError(
                "observable fixed-purpose CALL contracts lack construction evidence"
            )
        expected_counts = {
            "observable-builtin-class": 2,
            "observable-builtin-class-consuming": 2,
            "observable-isinstance": 3,
            "observable-isinstance-consuming": 3,
            "observable-list-append": 4,
            "observable-list-append-consuming": 4,
        }
        expected_count = expected_counts.get(construction_evidence.variant_id)
        if (
            construction_evidence.evidence_kind
            != "fixed-purpose-observable-call"
            or expected_count is None
            or len(construction_evidence.remaining_contracts) != expected_count
        ):
            raise ValueError("unknown observable fixed-purpose CALL contract variant")
        variant = construction_evidence.variant_id
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for index, postcondition in enumerate(
            construction_evidence.remaining_contracts
        ):
            boundary = (
                "direct-helper-completion"
                if index == 0
                else f"hybrid-observation-boundary-{index}"
            )
            approved = ApprovedContract(
                contract_id=(
                    f"cpython.call.purpose.{variant}.{boundary}.v1"
                ),
                semantic_boundary=boundary,
                value_domain="call result, exception, heap, and periodic observation",
                operation=(
                    construction_evidence.generic_operation
                    or "fixed-purpose-call-with-heap-and-periodic-effects"
                ),
                helper=None,
                precondition=(
                    "source-derived installer route, runtime guards, action, "
                    "cleanup, heap observation, and selected periodic profile"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if index == 0
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "call-alloc-init-frame-entry":
        if rule.fast_action.kind != "macro":
            raise ValueError("alloc-init CALL action is not an expanded macro")
        macro_name = rule.fast_action.uop.removeprefix("macro:")
        expected_source_contract = f"trusted:macro:{macro_name}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if (
            construction_evidence is None
            or construction_evidence.evidence_kind
            != "call-alloc-init-construction"
            or construction_evidence.variant_id not in {
                "cached-init-frame-entry",
                "cached-init-frame-entry-consuming",
            }
            or len(construction_evidence.remaining_contracts) != 2
        ):
            raise ValueError("alloc-init CALL contracts lack construction evidence")
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for index, postcondition in enumerate(
            construction_evidence.remaining_contracts
        ):
            boundary = (
                "cached-init-and-cleanup-completion"
                if index == 0
                else "alloc-init-profile-boundary"
            )
            approved = ApprovedContract(
                contract_id=f"cpython.call.alloc-init.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain="class-call allocation, init-frame, cleanup, and exception",
                operation=(
                    construction_evidence.generic_operation
                    or "class-call-with-init-frame-and-cleanup-effects"
                ),
                helper=None,
                precondition=(
                    "source-derived cache writer/reader, type-version, PEP 523, "
                    "recursion, stack-space, frame, and cleanup protocols"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if index == 0
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend in {
        "call-exact-builtin-class-one-arg",
        "call-fixed-purpose-native-one-arg",
    }:
        if rule.fast_action.kind != "uop":
            raise ValueError("fixed-purpose CALL action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("fixed-purpose CALL contracts lack construction evidence")
        one_arg = template.proof_backend == "call-exact-builtin-class-one-arg"
        expected_kind = (
            "exact-builtin-class-one-arg" if one_arg
            else "fixed-purpose-native-call"
        )
        allowed_variants = (
            {
                "builtin-class-type-one",
                "builtin-class-str-one",
                "builtin-class-tuple-one",
            }
            if one_arg
            else {"fixed-builtin-o", "fixed-len-one"}
        )
        if (
            construction_evidence.evidence_kind != expected_kind
            or construction_evidence.variant_id not in allowed_variants
        ):
            raise ValueError("unknown fixed-purpose CALL construction variant")
        if len(construction_evidence.remaining_contracts) != 1:
            raise ValueError(
                "fixed-purpose CALL hybrid contract registry is incomplete"
            )
        variant = construction_evidence.variant_id
        boundary = (
            "exact-builtin-class-direct-helper"
            if one_arg else f"{variant}-direct-helper"
        )
        approved = ApprovedContract(
            contract_id=f"cpython.call.fixed-purpose.{variant}.{boundary}.v1",
            semantic_boundary=boundary,
            value_domain=(
                "exact builtin type/str/tuple class installed at one argument"
                if one_arg else
                "source-selected METH_O builtin or interpreter len callable"
            ),
            operation=(
                construction_evidence.generic_operation
                or "fixed-purpose-one-argument-call"
            ),
            helper=None,
            precondition=(
                "source-derived installer route, one-argument invariant, "
                "runtime callable guards, direct action, cleanup, and effect profile"
            ),
            postcondition=construction_evidence.remaining_contracts[0],
            provenance=(
                "; ".join(construction_evidence.provenance)
                + f"; logical model selected by {template.template_id}"
            ),
            exclusions=PROFILE_EXCLUSIONS,
        )
        lint_contract(approved)
        return (
            ContractRequirement(
                contract_id=approved.contract_id,
                source_contract=expected_source_contract,
                semantic_boundary=approved.semantic_boundary,
                provenance=approved.provenance,
                exclusions=approved.exclusions,
            ),
        )
    if template.proof_backend == "call-exact-method-descriptor":
        if rule.fast_action.kind != "uop":
            raise ValueError("method-descriptor CALL action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError(
                "method-descriptor CALL contracts lack construction evidence"
            )
        if (
            construction_evidence.evidence_kind
            != "exact-method-descriptor-direct-call"
            or construction_evidence.variant_id
            not in {
                "descriptor-fastcall",
                "descriptor-fastcall-keywords",
                "descriptor-noargs",
                "descriptor-one-arg",
                "descriptor-fastcall-consuming",
                "descriptor-fastcall-keywords-consuming",
                "descriptor-noargs-consuming",
                "descriptor-one-arg-consuming",
            }
        ):
            raise ValueError("unknown method-descriptor CALL construction variant")
        if len(construction_evidence.remaining_contracts) != 2:
            raise ValueError(
                "method-descriptor CALL hybrid contract registry is incomplete"
            )
        specs = (
            (
                "shared-periodic-exception-observation",
                construction_evidence.remaining_contracts[0],
                False,
            ),
            (
                (
                    "exact-method-descriptor-consuming-direct-call"
                    if construction_evidence.variant_id.endswith("-consuming")
                    else "exact-method-descriptor-direct-helper"
                ),
                construction_evidence.remaining_contracts[1],
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=(
                    f"cpython.call.method-descriptor.{boundary}.v1"
                ),
                semantic_boundary=boundary,
                value_domain=(
                    "exact PyMethodDescr_Type callable with matching flags, "
                    "arity, and receiver type"
                ),
                operation=(
                    construction_evidence.generic_operation
                    or "exact-method-descriptor-call"
                ),
                helper=None,
                precondition=(
                    "source-derived specialize_method_descriptor selector, "
                    "exact descriptor, flags, arity, receiver, optional "
                    "recursion guard, stack cleanup, and effect order"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "call-exact-cfunction-fastcall":
        if rule.fast_action.kind != "uop":
            raise ValueError("builtin CALL action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("builtin CALL contracts lack construction evidence")
        if (
            construction_evidence.evidence_kind
            != "exact-cfunction-direct-call"
            or construction_evidence.variant_id
            not in {
                "builtin-fastcall",
                "builtin-fastcall-keywords",
                "builtin-fastcall-consuming",
                "builtin-fastcall-keywords-consuming",
            }
        ):
            raise ValueError("unknown builtin CALL construction variant")
        if len(construction_evidence.remaining_contracts) != 2:
            raise ValueError("builtin CALL hybrid contract registry is incomplete")
        direct_boundary = (
            "exact-cfunction-consuming-direct-call"
            if construction_evidence.variant_id.endswith("-consuming")
            else "exact-cfunction-direct-helper"
        )
        specs = (
            (
                "shared-periodic-exception-observation",
                construction_evidence.remaining_contracts[0],
                False,
            ),
            (
                direct_boundary,
                construction_evidence.remaining_contracts[1],
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=f"cpython.call.builtin-fast.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain="exact PyCFunction with a FASTCALL convention",
                operation=(
                    construction_evidence.generic_operation
                    or "exact-cfunction-call"
                ),
                helper=None,
                precondition=(
                    "source-derived specialize_c_call selector, exact-C-function "
                    "and flags guards, stack layout, cleanup, and effect order"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "call-non-python-general-vectorcall":
        if rule.fast_action.kind != "uop":
            raise ValueError("non-Python CALL action is not a direct uop")
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("non-Python CALL contracts lack construction evidence")
        if (
            construction_evidence.evidence_kind
            != "non-python-general-vectorcall"
            or construction_evidence.variant_id not in {
                "general-vectorcall",
                "general-vectorcall-consuming",
            }
        ):
            raise ValueError("unknown non-Python CALL construction variant")
        if len(construction_evidence.remaining_contracts) != 2:
            raise ValueError("non-Python CALL hybrid contract registry is incomplete")
        consuming = (
            construction_evidence.variant_id == "general-vectorcall-consuming"
        )
        specs = (
            (
                "generic-vectorcall-monitoring-observation",
                construction_evidence.remaining_contracts[0],
                False,
            ),
            (
                "shared-periodic-exception-observation",
                construction_evidence.remaining_contracts[1],
                False,
            ),
            (
                (
                    "specialized-consuming-pyobject-vectorcall"
                    if consuming
                    else "specialized-raw-vectorcall"
                ),
                (
                    "the extracted guarded direct uop shifts an optional self, "
                    "converts and consumes stackrefs around PyObject_Vectorcall, "
                    "and returns the same value or Python exception before the "
                    "shared periodic check"
                    if consuming
                    else "the extracted guarded direct uop shifts an optional "
                    "self, performs the raw stackref vectorcall, and returns "
                    "the same value or Python exception before the shared "
                    "periodic check"
                ),
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=(
                    "cpython.call.non-python.general-vectorcall."
                    f"{boundary}.v1"
                ),
                semantic_boundary=boundary,
                value_domain=(
                    "non-Python callable with positional stack arguments"
                ),
                operation=(
                    construction_evidence.generic_operation
                    or "non-python-call"
                ),
                helper=None,
                precondition=(
                    "source-derived fallback installation routes, exact "
                    "Python-callable exclusions, stack layout, and effect order"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend in {
        "call-keyword-python-frame",
        "call-missing-recursion-witness",
        "call-keyword-non-python-vectorcall",
        "call-extended-python-frame",
        "call-extended-non-python-direct",
    }:
        if (
            rule.fast_action.kind not in {"macro", "uop"}
            or (
                rule.fast_action.kind == "macro"
                and not rule.fast_action.uop.startswith("macro:")
            )
        ):
            raise ValueError("extended-call action kind is unsupported")
        source_identifier = (
            rule.fast_action.uop.removeprefix("macro:")
            if rule.fast_action.kind == "macro"
            else rule.fast_action.uop
        )
        expected_source_contract = (
            f"trusted:{rule.fast_action.kind}:{source_identifier}"
        )
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("extended-call contracts lack construction evidence")
        allowed_by_backend = {
            "call-keyword-python-frame": {
                "keyword-direct-python",
                "keyword-bound-python",
                "keyword-direct-python-implicit-stack",
                "keyword-bound-python-implicit-stack",
            },
            "call-missing-recursion-witness": {
                "keyword-bound-missing-recursion",
                "keyword-bound-missing-recursion-implicit-stack",
                "extended-python-missing-recursion",
            },
            "call-keyword-non-python-vectorcall": {
                "keyword-non-python-vectorcall",
                "keyword-non-python-vectorcall-consuming",
            },
            "call-extended-python-frame": {
                "extended-python-guarded"
            },
            "call-extended-non-python-direct": {
                "extended-non-python-direct"
            },
        }
        allowed = allowed_by_backend[template.proof_backend]
        variant = construction_evidence.variant_id
        if variant not in allowed:
            raise ValueError(f"unknown extended-call variant {variant}")
        if len(construction_evidence.remaining_contracts) != 3:
            raise ValueError("extended-call hybrid contract registry is incomplete")
        if template.proof_backend == "call-keyword-python-frame":
            implicit_keyword = variant.endswith("-implicit-stack")
            final_specs = (
                (
                    "generic-keyword-call-observation",
                    "the generic model retains keyword binding, recursion checks, "
                    "Python-call events, returns, and exceptions",
                    False,
                ),
                (
                    "specialized-keyword-frame-entry",
                    (
                        "the extracted implicit-stack guarded macro binds "
                        "keywords at the composite boundary, accounts for "
                        "recursion, saves the return offset, and enters the frame"
                        if implicit_keyword
                        else "the extracted guarded macro binds keywords, "
                        "accounts for recursion, saves the return offset, and "
                        "enters the frame"
                    ),
                    True,
                ),
            )
        elif template.proof_backend == "call-missing-recursion-witness":
            if (
                not construction_evidence.failure_witness_theorem
                or not construction_evidence.failure_state_predicate
                or not construction_evidence.failure_generic_observation
                or not construction_evidence.failure_specialized_observation
                or construction_evidence.bug_classification is not False
            ):
                raise ValueError("extended-call negative witness evidence is incomplete")
            final_specs = (
                (
                    "generic-recursion-observation",
                    "at the extracted zero-budget witness the generic inline-frame "
                    "entry produces the recorded recursion exception observation",
                    False,
                ),
                (
                    "specialized-unchecked-frame-observation",
                    "at the same witness the extracted specialized frame path "
                    "decrements the budget without first checking it and produces "
                    "the recorded distinct observation",
                    True,
                ),
            )
        elif template.proof_backend == "call-keyword-non-python-vectorcall":
            consuming_keyword = (
                variant == "keyword-non-python-vectorcall-consuming"
            )
            final_specs = (
                (
                    "generic-keyword-vectorcall-observation",
                    "the generic model retains the non-Python keyword call, "
                    "return, Python exception, and periodic exception",
                    False,
                ),
                (
                    (
                        "specialized-consuming-pyobject-keyword-vectorcall"
                        if consuming_keyword
                        else "specialized-raw-keyword-vectorcall"
                    ),
                    (
                        "the extracted non-Python path converts and consumes "
                        "stackrefs around PyObject_Vectorcall, closes kwnames, "
                        "and preserves the result and periodic observation"
                        if consuming_keyword
                        else "the extracted non-Python path performs raw keyword "
                        "vectorcall with the same result and periodic observation"
                    ),
                    True,
                ),
            )
        elif template.proof_backend == "call-extended-python-frame":
            final_specs = (
                (
                    "generic-extended-python-call-observation",
                    "the generic model retains tuple conversion, recursion checks, "
                    "Python-call events, returns, and exceptions",
                    False,
                ),
                (
                    "specialized-extended-python-frame-entry",
                    "the extracted guarded macro normalizes the argument tuple, "
                    "checks recursion, binds the extended call, and enters the frame",
                    True,
                ),
            )
        else:
            final_specs = (
                (
                    "generic-extended-external-call-observation",
                    "the generic model retains tuple conversion, external call, "
                    "return, Python exception, and periodic exception",
                    False,
                ),
                (
                    "specialized-direct-pyobject-call",
                    "the extracted non-Python extended path normalizes the "
                    "argument tuple and performs the equivalent direct call",
                    True,
                ),
            )
        hybrid_boundaries = (
            "installation-selector-and-callable-stability",
            "argument-binding-and-frame-construction",
            "source-stack-and-profile-preconditions",
        )
        specs = (
            *(
                (boundary, postcondition, False)
                for boundary, postcondition in zip(
                    hybrid_boundaries,
                    construction_evidence.remaining_contracts,
                    strict=True,
                )
            ),
            *final_specs,
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=f"cpython.call.extended.{variant}.{boundary}.v1",
                semantic_boundary=boundary,
                value_domain="guarded Python keyword or extended-call frame entry",
                operation=(construction_evidence.generic_operation or "extended-call"),
                helper=None,
                precondition=(
                    "source-derived installer route, guard/effect order, frame "
                    "protocol, and generic recursion-entry evidence"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "call-python-function-frame":
        if (
            rule.fast_action.kind != "macro"
            or not rule.fast_action.uop.startswith("macro:")
        ):
            raise ValueError("Python-call frame action is not an expanded macro")
        expected_source_contract = (
            f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
        )
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("Python-call contracts lack construction evidence")
        variant = construction_evidence.variant_id
        if variant not in {
            "direct-exact",
            "bound-exact",
            "direct-general",
            "bound-general",
            "direct-exact-implicit-stack",
            "bound-exact-implicit-stack",
            "direct-general-implicit-stack",
            "bound-general-implicit-stack",
        }:
            raise ValueError(f"unknown Python-call frame variant {variant}")
        if len(construction_evidence.remaining_contracts) != 3:
            raise ValueError("Python-call hybrid contract registry is incomplete")
        semantic_boundaries = (
            "function-version-and-default-vectorcall-stability",
            "argument-binding-and-frame-transfer-equivalence",
            "generic-vectorcall-monitoring-observation",
        )
        specs = (
            *(
                (
                    f"cpython.call.frame.{variant}.{boundary}.v1",
                    boundary,
                    postcondition,
                    False,
                )
                for boundary, postcondition in zip(
                    semantic_boundaries,
                    construction_evidence.remaining_contracts,
                    strict=True,
                )
            ),
            (
                f"cpython.call.frame.{variant}.generic-observation.v1",
                "generic-python-call-and-exception-observation",
                "the generic model retains Python argument binding, callable "
                "execution, return and exception outcomes, recursion checks, "
                "and observable Python-call events",
                False,
            ),
            (
                f"cpython.call.frame.{variant}.fast-frame-entry.v1",
                "specialized-python-frame-entry",
                "the extracted guarded macro performs the selected exact or "
                "general argument transfer, return-offset save, recursion "
                "accounting, and frame switch protocol"
                + (
                    ", with the composite macro's implicit stack boundary "
                    "denoting the same callable, self, and argument state"
                    if variant.endswith("-implicit-stack")
                    else ""
                ),
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for contract_id, boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain="guarded exact Python function or bound-method call",
                operation="python-call-with-frame-and-exception-effects",
                helper=None,
                precondition=(
                    "source-derived dispatcher route, function-version cache "
                    "writer/reader join, invalidation, guard, and frame protocol"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "store-attr-versioned-mutation":
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("STORE_ATTR contracts lack construction evidence")
        variant = construction_evidence.variant_id
        if variant not in {
            "object-slot", "managed-inline", "materialized-dict-hint"
        }:
            raise ValueError(f"unknown STORE_ATTR contract variant {variant}")
        if len(construction_evidence.remaining_contracts) != 3:
            raise ValueError("STORE_ATTR hybrid contract registry is incomplete")
        semantic_boundaries = (
            "descriptor-store-routing-and-type-version-stability",
            "variant-specific-mutation-layout-and-observable-effect",
            "reference-counting-and-free-threaded-lock-profile",
        )
        specs = (
            *(
                (
                    f"cpython.store-attr.{variant}.{boundary}.v1",
                    boundary,
                    postcondition,
                    False,
                )
                for boundary, postcondition in zip(
                    semantic_boundaries,
                    construction_evidence.remaining_contracts,
                    strict=True,
                )
            ),
            (
                f"cpython.store-attr.{variant}.generic-observation.v1",
                "generic-descriptor-and-store-effect-observation",
                "the generic model retains descriptor setter calls, user-defined "
                "attribute stores, slot and inline writes, dict modification "
                "notifications, insertion-order events, and exceptions",
                False,
            ),
            (
                f"cpython.store-attr.{variant}.fast-mutation.v1",
                "specialized-store-mutation-and-notification",
                "the extracted guarded action performs the selected source-derived "
                "heap mutation and observable notification protocol",
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for contract_id, boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain="attribute store under guarded cache/mutation routing",
                operation="attribute-store-with-descriptor-and-mutation-effects",
                helper=None,
                precondition=(
                    "source-derived descriptor route, cache writer/reader join, "
                    "version/lock guards, and mutation-effect validation"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "load-attr-class-descriptor-cache":
        if rule.fast_action.kind == "uop":
            expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        elif (
            rule.fast_action.kind == "macro"
            and rule.fast_action.uop.startswith("macro:")
        ):
            expected_source_contract = (
                f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
            )
        else:
            raise ValueError("class LOAD_ATTR fast action kind changed")
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("class LOAD_ATTR contracts lack construction evidence")
        variant = construction_evidence.variant_id
        if variant not in {
            "immutable-metaclass",
            "versioned-metaclass",
            "versioned-metaclass-class-first",
        }:
            raise ValueError(f"unknown class LOAD_ATTR contract variant {variant}")
        if len(construction_evidence.remaining_contracts) != 3:
            raise ValueError("class LOAD_ATTR hybrid contract registry is incomplete")
        semantic_boundaries = (
            "metaclass-descriptor-classification-and-version-stability",
            "class-descriptor-classification-and-version-stability",
            "borrowed-class-descriptor-lifetime",
        )
        specs = (
            *(
                (
                    f"cpython.load-attr.class.{variant}.{boundary}.v1",
                    boundary,
                    postcondition,
                    False,
                )
                for boundary, postcondition in zip(
                    semantic_boundaries,
                    construction_evidence.remaining_contracts,
                    strict=True,
                )
            ),
            (
                f"cpython.load-attr.class.{variant}.generic-observation.v1",
                "generic-metaclass-and-class-lookup-observation",
                "the generic model retains metaclass descriptor calls, "
                "metaclass user code, dynamic class lookup, missing attributes, "
                "and their observable events",
                False,
            ),
            (
                f"cpython.load-attr.class.{variant}.fast-result.v1",
                "specialized-cached-class-descriptor-result",
                "the guarded extracted action returns the cached class "
                "descriptor under the selected class/metaclass version protocol",
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for contract_id, boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain="class attribute lookup under guarded descriptor cache",
                operation="class-attribute-lookup-with-metaclass-effects",
                helper=None,
                precondition=(
                    "source-derived class installer route, cache writer/reader "
                    "join, exact-class guard, and recursive version invalidation"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "load-attr-method-descriptor-cache":
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("method LOAD_ATTR contracts lack construction evidence")
        variant = construction_evidence.variant_id
        variants = {
            "method-with-values",
            "nondescriptor-with-values",
            "method-with-values-type-version-only",
            "nondescriptor-with-values-type-version-only",
            "method-no-dict",
            "nondescriptor-no-dict",
            "method-lazy-dict",
        }
        variants |= {
            f"{variant}-tier1-deopt" for variant in tuple(variants)
        }
        if variant not in variants:
            raise ValueError(f"unknown method LOAD_ATTR contract variant {variant}")
        shared_keys_owner_protocol = (
            "with-values-type-version-only" in variant
        )
        semantic_boundaries = (
            "descriptor-classification-and-type-version-stability",
            "borrowed-descriptor-lifetime",
            (
                "instance-dict-layout-and-shared-keys-owner-invalidation"
                if shared_keys_owner_protocol
                else "instance-dict-layout-and-keys-version-stability"
            ),
        )
        if len(construction_evidence.remaining_contracts) not in {2, 3}:
            raise ValueError("method LOAD_ATTR hybrid contract registry is incomplete")
        specs = (
            *(
                (
                    f"cpython.load-attr.method.{variant}.{boundary}.v1",
                    boundary,
                    postcondition,
                    False,
                )
                for boundary, postcondition in zip(
                    semantic_boundaries,
                    construction_evidence.remaining_contracts,
                )
            ),
            (
                f"cpython.load-attr.method.{variant}.generic-observation.v1",
                "generic-descriptor-routing-observation",
                "the generic model retains descriptor calls, user-defined "
                "attribute code, instance lookup, missing-attribute outcomes, "
                "and method versus nondescriptor stack shape",
                False,
            ),
            (
                f"cpython.load-attr.method.{variant}.fast-result.v1",
                "specialized-cached-descriptor-result",
                "the extracted guarded uop returns the cached descriptor and "
                "self/null protocol represented by the selected variant",
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for contract_id, boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain="attribute owner under a cached descriptor routing guard",
                operation="attribute-lookup-with-descriptor-routing-effects",
                helper=None,
                precondition=(
                    "source-derived installer route, union cache writer/reader "
                    "join, guard protocol, and type invalidation evidence"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "load-attr-callable-frame":
        if rule.fast_action.kind == "macro":
            expected_source_contract = f"trusted:macro:{rule.name}"
        elif rule.fast_action.kind == "uop":
            expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        else:
            raise ValueError("callable LOAD_ATTR action boundary changed")
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("callable LOAD_ATTR contracts lack construction evidence")
        variant = construction_evidence.variant_id
        if variant not in {
            "property-frame",
            "getattribute-frame",
            "property-live-code-shape-tier1",
            "getattribute-monolithic-tier1",
        }:
            raise ValueError(
                f"unknown callable LOAD_ATTR contract variant {variant}"
            )
        if len(construction_evidence.remaining_contracts) != 2:
            raise ValueError("callable LOAD_ATTR hybrid contract registry is incomplete")
        kind = (
            "property"
            if variant.startswith("property")
            else "getattribute"
        )
        stability_contract_id = (
            f"cpython.load-attr.callable.{kind}.live-code-shape.v1"
            if variant == "property-live-code-shape-tier1"
            else f"cpython.load-attr.callable.{kind}.function-version.v1"
        )
        stability_boundary = (
            "live-python-function-pointer-and-code-shape-guards"
            if variant == "property-live-code-shape-tier1"
            else "python-function-version-stability"
        )
        specs = (
            (
                f"cpython.load-attr.callable.{kind}.descriptor-routing.v1",
                "descriptor-selection-and-type-version-stability",
                construction_evidence.remaining_contracts[0],
                False,
            ),
            (
                stability_contract_id,
                stability_boundary,
                construction_evidence.remaining_contracts[1],
                False,
            ),
            (
                f"cpython.load-attr.callable.{kind}.generic-observation.v1",
                "generic-call-observation",
                "the generic model preserves which Python callable is invoked, "
                "its owner/name arguments, successful result, and call event",
                False,
            ),
            (
                f"cpython.load-attr.callable.{kind}.frame-entry.v1",
                "specialized-python-frame-entry",
                "the guarded extracted macro enters the cached Python function "
                "with the source-derived positional arguments and observable call",
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for contract_id, boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain=(
                    "attribute owner under guarded callable LOAD_ATTR frame entry"
                ),
                operation="attribute-lookup-with-observable-python-call",
                helper=None,
                precondition=(
                    "source-derived descriptor path, cache writer/reader join, "
                    "guard protocol, and the selected type/function stability evidence"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "load-attr-versioned-cache":
        expected_source_contract = f"trusted:uop:{rule.fast_action.uop}"
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("LOAD_ATTR contracts lack construction evidence")
        variant = construction_evidence.variant_id
        variant_contracts = {
            "inline-values": (
                (
                    "cpython.load-attr.descriptor-type-routing.v1",
                    "descriptor-classification-and-type-version-stability",
                ),
                (
                    "cpython.load-attr.inline-values-layout.v1",
                    "inline-values-name-offset-and-shared-keys-stability",
                ),
            ),
            "object-slot": (
                (
                    "cpython.load-attr.descriptor-type-routing.v1",
                    "descriptor-classification-and-type-version-stability",
                ),
                (
                    "cpython.load-attr.object-slot-layout.v1",
                    "object-slot-offset-and-raw-pointer-read",
                ),
            ),
            "object-slot-audit-only": (
                (
                    "cpython.load-attr.descriptor-type-routing.v1",
                    "descriptor-classification-and-type-version-stability",
                ),
                (
                    "cpython.load-attr.object-slot-audit-only-layout.v1",
                    "object-slot-offset-and-raw-pointer-read-without-after-items",
                ),
            ),
            "materialized-dict-hint": (
                (
                    "cpython.load-attr.descriptor-type-routing.v1",
                    "descriptor-classification-and-type-version-stability",
                ),
                (
                    "cpython.load-attr.materialized-dict-hint.v1",
                    "managed-dict-routing-and-hint-revalidation",
                ),
            ),
            "module-dict": (
                (
                    "cpython.load-attr.module-dict-routing.v1",
                    "module-getattro-and-dict-keys-version-index-stability",
                ),
            ),
            "module-dict-getattr-absence": (
                (
                    "cpython.load-attr.module-getattr-absence-routing.v1",
                    "module-getattr-absence-and-dict-keys-version-index-stability",
                ),
            ),
        }
        try:
            semantic_specs = variant_contracts[variant]
        except KeyError as error:
            raise ValueError(f"unknown LOAD_ATTR contract variant {variant}") from error
        if len(semantic_specs) != len(construction_evidence.remaining_contracts):
            raise ValueError("LOAD_ATTR hybrid contract registry is incomplete")
        specs = (
            *(
                (contract_id, boundary, postcondition, False)
                for (contract_id, boundary), postcondition in zip(
                    semantic_specs, construction_evidence.remaining_contracts
                )
            ),
            (
                "cpython.load-attr.generic-observation.v1",
                "generic-attribute-lookup-observation",
                "the generic model preserves descriptor calls, user-defined "
                "attribute code, successful results, and AttributeError outcomes",
                False,
            ),
            (
                f"cpython.load-attr.fast-cache-read.{variant}.v1",
                "specialized-attribute-cache-read",
                "the extracted guarded cache read implements the modeled direct "
                "attribute result step",
                True,
            ),
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for contract_id, boundary, postcondition, source_fast_contract in specs:
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain="attribute owner under a versioned direct-cache guard",
                operation="attribute-lookup-with-descriptor-user-code",
                helper=None,
                precondition=(
                    "source-derived installation path, cache writer/reader join, "
                    "guard protocol, and applicable invalidation certificate"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if source_fast_contract
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend == "load-global-ordered-cache":
        expected_source_contract = (
            f"trusted:macro:{rule.name}"
            if rule.fast_action.kind == "macro"
            else f"trusted:uop:{rule.fast_action.uop}"
        )
        if rule.fast_action.trusted_contract != expected_source_contract:
            raise ValueError(
                f"required source contract {expected_source_contract!r} is absent"
            )
        if construction_evidence is None:
            raise ValueError("LOAD_GLOBAL contracts lack construction evidence")
        if len(construction_evidence.remaining_contracts) != 3:
            raise ValueError("LOAD_GLOBAL hybrid contract registry is incomplete")
        ids = (
            "cpython.load-global.dict-version-routing.v1",
            "cpython.load-global.name-index-provenance.v1",
            "cpython.load-global.generic-ordered-lookup.v1",
            "cpython.load-global.fast-cache-read.v1",
        )
        boundaries = (
            "dict-version-stability",
            "cached-name-index-provenance",
            "generic-ordered-lookup",
            "specialized-cache-read",
        )
        postconditions = (
            *construction_evidence.remaining_contracts,
            "the extracted guarded cache read implements the modeled fast step",
        )
        provenance = (
            "; ".join(construction_evidence.provenance)
            + f"; logical model selected by {template.template_id}"
        )
        requirements: list[ContractRequirement] = []
        for index, (contract_id, boundary, postcondition) in enumerate(
            zip(ids, boundaries, postconditions)
        ):
            approved = ApprovedContract(
                contract_id=contract_id,
                semantic_boundary=boundary,
                value_domain="exact globals/builtins dictionaries",
                operation="ordered-global-lookup",
                helper=None,
                precondition=(
                    "source-derived installation path, cache layout, and "
                    "guard certificate"
                ),
                postcondition=postcondition,
                provenance=provenance,
                exclusions=PROFILE_EXCLUSIONS,
            )
            lint_contract(approved)
            requirements.append(
                ContractRequirement(
                    contract_id=approved.contract_id,
                    source_contract=(
                        expected_source_contract
                        if index == 3
                        else f"trusted-hybrid:{approved.contract_id}"
                    ),
                    semantic_boundary=approved.semantic_boundary,
                    provenance=approved.provenance,
                    exclusions=approved.exclusions,
                )
            )
        return tuple(requirements)
    if template.proof_backend != "subscript-hybrid-getitem":
        return (
            requirement_for(
                template,
                rule,
                c_helper_verification=c_helper_verification,
            ),
        )
    expected_source_contract = f"trusted:macro:{rule.name}"
    if rule.fast_action.trusted_contract != expected_source_contract:
        raise ValueError(
            f"required source contract {expected_source_contract!r} is absent"
        )
    if construction_evidence is None:
        raise ValueError("getitem hybrid contracts lack construction evidence")
    if len(construction_evidence.remaining_contracts) != 3:
        raise ValueError("getitem hybrid contract registry is incomplete")
    contract_ids = (
        "cpython.subscript.getitem.cache-invalidation.v1",
        "cpython.subscript.getitem.function-version-call.v1",
        "cpython.subscript.getitem.frame-entry.v1",
    )
    boundaries = (
        "type-cache-construction-and-invalidation",
        "function-version-stability",
        "python-frame-entry",
    )
    provenance = (
        "; ".join(construction_evidence.provenance)
        + f"; logical model selected by {template.template_id}"
    )
    requirements: list[ContractRequirement] = []
    for index, (contract_id, boundary, postcondition) in enumerate(
        zip(contract_ids, boundaries, construction_evidence.remaining_contracts)
    ):
        approved = ApprovedContract(
            contract_id=contract_id,
            semantic_boundary=boundary,
            value_domain="heap-type × exact-python-function",
            operation="subscript",
            helper=None,
            precondition=(
                "source-derived installer, cache producer/consumer, and "
                "invalidation certificate"
            ),
            postcondition=postcondition,
            provenance=provenance,
            exclusions=PROFILE_EXCLUSIONS,
        )
        lint_contract(approved)
        requirements.append(
            ContractRequirement(
                contract_id=approved.contract_id,
                source_contract=(
                    expected_source_contract
                    if index == 2
                    else f"trusted-hybrid:{approved.contract_id}"
                ),
                semantic_boundary=approved.semantic_boundary,
                provenance=approved.provenance,
                exclusions=approved.exclusions,
            )
        )
    return tuple(requirements)


def requirements_for_structural_blueprint(
    template: ExtractionAdapterSpec,
    rule: SpecializationRule,
    blueprint: StructuralProofBlueprint,
    construction_evidence: ConstructionEvidence | None,
    *,
    c_helper_verification: CompactLongCVerificationReport | None = None,
) -> tuple[ContractRequirement, ...]:
    """Render contracts for an assembled structural design.

    Source-bound atomic/frontier evidence supplies the contract bundle. The
    renderer terminal is intentionally unable to substitute a leaf-profile
    contract or change the selected semantic design.
    """

    validate_structural_proof_blueprint(blueprint)
    if construction_evidence is None:
        raise ValueError("structural blueprint lacks construction evidence")
    if (
        blueprint.construction_kind != construction_evidence.evidence_kind
        or blueprint.generic_operation
        != (construction_evidence.generic_operation or "unresolved")
        or blueprint.installation_components
        != structural_protocol_components(
            construction_evidence.installation_invariant
        )
        or blueprint.producer_consumer_components
        != structural_protocol_components(
            construction_evidence.producer_consumer_protocol
        )
        or blueprint.stability_components
        != structural_protocol_components(
            construction_evidence.stability_protocol
        )
        or blueprint.execution_components
        != structural_protocol_components(
            construction_evidence.execution_protocol
        )
    ):
        raise ValueError("structural blueprint/construction evidence drift")

    source = construction_evidence.guard_directed_source
    if source is not None:
        if (
            blueprint.source_transition_kind != source.transition_kind
            or blueprint.source_semantic_atoms
            != tuple(sorted(source.semantic_atoms))
            or blueprint.source_semantic_atoms == ()
            or blueprint.source_binding_sha256 is None
        ):
            raise ValueError(
                "structural blueprint/source-effect evidence drift"
            )
        if source.frontier_contracts != construction_evidence.remaining_contracts:
            raise ValueError(
                "structural source frontier/contract projection drift"
            )
        frontier = source.frontier_contracts
    else:
        frontier = construction_evidence.remaining_contracts
    if not frontier:
        raise ValueError(
            "new structural combination lacks reviewed semantic frontier"
        )

    expected_source_contract = (
        f"trusted:macro:{rule.fast_action.uop.removeprefix('macro:')}"
        if rule.fast_action.kind == "macro"
        else f"trusted:uop:{rule.fast_action.uop}"
    )
    if rule.fast_action.trusted_contract != expected_source_contract:
        raise ValueError(
            f"required source contract {expected_source_contract!r} is absent"
        )
    provenance = (
        "; ".join(construction_evidence.provenance)
        + "; source-assembled structural blueprint "
        + blueprint.semantic_id
    )
    requirements = [
        ContractRequirement(
            contract_id=_derived_contract_id(
                blueprint.semantic_id, "specialized-transition"
            ),
            source_contract=expected_source_contract,
            semantic_boundary="source-assembled-specialized-transition",
            provenance=provenance,
            exclusions=PROFILE_EXCLUSIONS,
            preconditions=(
                ContractPredicate(
                    "construction", "semantic-kind", blueprint.construction_kind
                ),
                ContractPredicate(
                    "transition", "generic-operation", blueprint.generic_operation
                ),
                ContractPredicate(
                    "source-effect", "binding", "content-addressed"
                ),
            ),
            postconditions=(
                ContractPredicate(
                    "specialized-transition",
                    "observation",
                    "source-effect-frontier-equivalent",
                ),
            ),
        )
    ]
    requirements.extend(
        ContractRequirement(
            contract_id=_derived_contract_id(
                blueprint.semantic_id, "frontier", str(index)
            ),
            source_contract=(
                "trusted-hybrid:"
                + _derived_contract_id(
                    blueprint.semantic_id, "frontier", str(index)
                )
            ),
            semantic_boundary=f"source-effect-frontier-{index}",
            provenance=provenance + f"; reviewed frontier: {statement}",
            exclusions=PROFILE_EXCLUSIONS,
            postconditions=(
                ContractPredicate(
                    "frontier", "reviewed-observation-boundary", statement
                ),
            ),
        )
        for index, statement in enumerate(frontier, start=1)
    )
    return tuple(requirements)


def requirements_for_direct_contract(
    rule: SpecializationRule,
    contract: DirectAdapterContract,
) -> tuple[ContractRequirement, ...]:
    """Render one generic contract from the exact atomic binding.

    Concrete atom values stay in provenance. The reusable contract schema has
    a fixed set of slots, so adding a new combination of already reviewed
    atoms cannot require a new leaf contract template.
    """

    validate_direct_adapter_contract(contract)
    expected_source_contract = (
        f"trusted:{contract.source_helper}"
        if contract.source_helper is not None
        else f"trusted:uop:{rule.fast_action.uop}"
    )
    if rule.fast_action.trusted_contract != expected_source_contract:
        raise ValueError(
            f"required source contract {expected_source_contract!r} is absent"
        )
    atom_receipts = ",".join(
        atom.semantic_sha256 for atom in contract.expected_atoms
    )
    provenance = (
        f"{rule.source.file}:{rule.fast_action.source_line}; "
        f"source-assembled direct contract {contract.semantic_id}; "
        f"binding sha256={contract.binding_sha256}; atoms={atom_receipts}"
    )
    return (
        ContractRequirement(
            contract_id=_derived_contract_id(
                contract.semantic_id, "specialized-transition"
            ),
            source_contract=expected_source_contract,
            semantic_boundary="source-assembled-direct-transition",
            provenance=provenance,
            exclusions=PROFILE_EXCLUSIONS,
            preconditions=(
                ContractPredicate(
                    "semantic-binding", "exact-atomic-coverage", "true"
                ),
                ContractPredicate(
                    "source-contract", "binding", "content-addressed"
                ),
            ),
            postconditions=(
                ContractPredicate(
                    "specialized-transition",
                    "guarded-generic-agreement",
                    "preserved",
                ),
            ),
        ),
    )
