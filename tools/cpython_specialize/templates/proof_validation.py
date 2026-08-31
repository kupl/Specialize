from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
import re

from ..ir import SpecializationRule
from ..predicate_semantics import PredicateSemanticBinding
from .normalize import NormalizedRule
from .schema import (
    ContractRequirement,
    FactProvenance,
    PositiveProofBinding,
    ProofPlan,
)
from .fact_provenance import fact_provenance_sha256
from .template_soundness import TemplateSoundnessError, soundness_for


POSITIVE_PROOF_BINDING_SCHEMA_VERSION = 5


class PositiveProofValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ValidatedPositiveProof:
    refinement_theorem: str
    theorem_statement_sha256: str
    evidence_bundle_sha256: str


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _canonical_rocq_term(value: str) -> str:
    return " ".join(value.split()).removesuffix(".").rstrip()


def _theorem_sha256(statement: str) -> str:
    return _sha256_text(_canonical_rocq_term(statement))


def positive_evidence_bundle_sha256(binding: PositiveProofBinding) -> str:
    return _sha256_text(_canonical_json(asdict(binding)))


def build_positive_proof_binding(
    rule: SpecializationRule,
    nsir: NormalizedRule,
    *,
    template_id: str,
    template_bindings: tuple[tuple[str, str], ...],
    obligations: tuple[str, ...],
    contracts: tuple[ContractRequirement, ...],
    profile_exclusions: tuple[str, ...],
    source_evidence: tuple[str, ...],
    fact_provenance: tuple[FactProvenance, ...] = (),
    fact_provenance_sha256: str = "",
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = (),
) -> PositiveProofBinding:
    return PositiveProofBinding(
        schema_version=POSITIVE_PROOF_BINDING_SCHEMA_VERSION,
        template_id=template_id,
        template_bindings=template_bindings,
        nsir_fingerprint=nsir.fingerprint(),
        nsir_semantic_sha256=_sha256_text(_canonical_json(nsir.semantic_dict())),
        nsir_payload_sha256=_sha256_text(_canonical_json(asdict(nsir))),
        source_rule_sha256=_sha256_text(_canonical_json(asdict(rule))),
        source_version=rule.source.cpython_version,
        source_commit=rule.source.commit,
        source_file=rule.source.file,
        source_line=rule.source.line,
        opcode=rule.name,
        opcode_number=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=tuple(
            getattr(part, "name", "flush") for part in rule.parts
        ),
        state_counter_access_facts=tuple(
            (
                getattr(part, "name", "flush"),
                getattr(part, "body_sha256", ""),
                access.target,
                access.access_kind,
                access.delta,
                access.condition,
                access.source_line,
                access.statement_sha256,
            )
            for part in rule.parts
            for access in getattr(part, "state_counter_accesses", ())
        ),
        guard_facts=tuple(
            (
                guard.uop,
                guard.exit_kind,
                guard.predicate or "",
                guard.condition,
                _canonical_json(guard.stack_offsets),
                _canonical_json(guard.stack_offset_expressions),
            )
            for guard in rule.guards
        ),
        fast_action_kind=rule.fast_action.kind,
        fast_action_uop=rule.fast_action.uop,
        fast_action_helper=rule.fast_action.helper or "",
        fast_action_operation=rule.fast_action.semantic_operation or "",
        fast_action_body_sha256=_sha256_text(rule.fast_action.body),
        action_precondition_facts=tuple(
            (
                precondition.predicate or "",
                precondition.condition,
                precondition.semantic_kind,
                _canonical_json(precondition.operands),
                _canonical_json(precondition.stack_operands),
                _canonical_json(precondition.stack_offsets),
                _canonical_json(
                    precondition.stack_offset_expressions
                ),
                precondition.source_line,
            )
            for precondition in rule.fast_action.preconditions
        ),
        obligations=obligations,
        contracts=contracts,
        profile_exclusions=profile_exclusions,
        source_evidence=source_evidence,
        fact_provenance=fact_provenance,
        fact_provenance_sha256=fact_provenance_sha256,
        predicate_semantics=predicate_semantics,
    )


def _decode_rocq_string(value: str) -> str:
    return value.replace('""', '"')


def _string_definition(source: str, name: str) -> str:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:\s*string\s*:=\s*"
        r'"((?:[^"]|"")*)"\s*\.',
        source,
    )
    if match is None:
        raise PositiveProofValidationError(
            f"generated proof lacks string definition {name}"
        )
    return _decode_rocq_string(match.group(1))


def _nat_definition(source: str, name: str) -> int:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:\s*nat\s*:=\s*(\d+)\s*\.",
        source,
    )
    if match is None:
        raise PositiveProofValidationError(
            f"generated proof lacks nat definition {name}"
        )
    return int(match.group(1))


def _optional_string_list_definition(
    source: str, name: str
) -> tuple[str, ...] | None:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:\s*list\s+string\s*:=\s*"
        r"(\[.*?\])\s*\.",
        source,
        re.DOTALL,
    )
    if match is None:
        return None
    return tuple(
        _decode_rocq_string(item)
        for item in re.findall(r'"((?:[^"]|"")*)"', match.group(1))
    )


def _obligation_kind_list_definition(
    source: str, name: str
) -> tuple[str, ...] | None:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:"
        r"\s*list\s*\(CPythonEffectBridges\.LowerObligationKind"
        r"\s+CPythonEffectBridges\.\w+Stage\)\s*:=\s*"
        r"(.*?)\bnil\s*\.",
        source,
        re.DOTALL,
    )
    if match is None:
        return None
    return tuple(
        re.findall(r"CPythonEffectBridges\.([A-Z]\w+)", match.group(1))
    )


def _theorem_declarations(
    source: str,
) -> tuple[tuple[str, str, str], ...]:
    return tuple(
        (name, statement, proof)
        for name, statement, proof in re.findall(
            r"\bTheorem\s+(\w+)\s*:(.*?)\.\s*Proof\s*\.(.*?)\bQed\s*\.",
            source,
            re.DOTALL,
        )
    )


def _positive_dispatch_theorem(
    source: str,
    template_id: str | None = None,
) -> tuple[str, str, str]:
    declarations = _theorem_declarations(source)
    positive_refinement_markers = (
        "contextual_refinement",
        "contextual_relational_refinement",
        # This record contains both exact source/Clight receipts and the
        # one-argument [contextual_refinement] field.  Treating only the
        # projected field as a local refinement would make the dependency
        # walker stop before the checked receipt constructor.
        "OneArgSourceCheckedRefinement",
        "FixedLenSourceCheckedRefinement",
    )

    def is_positive_refinement(statement: str) -> bool:
        return (
            any(
                marker in statement
                for marker in positive_refinement_markers
            )
            and not any(
                f"~ {marker}" in statement
                for marker in positive_refinement_markers
            )
        )

    candidates = tuple(
        (name, statement, proof)
        for name, statement, proof in declarations
        if is_positive_refinement(statement)
        and "dispatch" in statement
    )
    canonical = tuple(
        candidate
        for candidate in candidates
        if candidate[0] == "extracted_dispatch_matches_generic"
    )
    if not canonical:
        canonical = tuple(
            candidate
            for candidate in candidates
            if candidate[0]
            == "extracted_conditional_contextual_refinement"
        )
    if canonical:
        candidates = canonical
    if len(candidates) != 1:
        raise PositiveProofValidationError(
            "generated proof must expose exactly one positive dispatch refinement theorem"
        )
    name, statement, proof = candidates[0]
    canonical = _canonical_rocq_term(statement)
    if not canonical.startswith("forall "):
        raise PositiveProofValidationError(
            "positive dispatch refinement theorem is not universally quantified"
        )
    if "generic" not in canonical:
        raise PositiveProofValidationError(
            "positive dispatch refinement theorem lacks a generic observation"
        )
    allowed_dependencies = {
        "CPythonSpecialization.conditional_contextual_refinement",
        "dispatch_matches_generic",
    }
    if template_id is not None:
        try:
            entry = soundness_for(template_id)
        except TemplateSoundnessError:
            pass
        else:
            if entry.theorem_name is not None:
                allowed_dependencies.add(entry.theorem_name)
                # Generated modules import their family model and normally
                # invoke the recorded theorem without its module qualifier.
                # Treat that exact basename as the same dependency; the
                # template-soundness validator separately binds the fully
                # qualified theorem name and source hash.
                allowed_dependencies.add(entry.theorem_name.rpartition(".")[-1])
            for variant in entry.theorem_variants:
                allowed_dependencies.add(variant.theorem_name)
                allowed_dependencies.add(
                    variant.theorem_name.rpartition(".")[-1]
                )
    local_refinements = {
        local_name: local_proof
        for local_name, local_statement, local_proof in declarations
        if is_positive_refinement(local_statement)
    }

    def reaches_allowed_dependency(
        current_proof: str,
        visited: frozenset[str],
    ) -> bool:
        if any(
            dependency in current_proof
            for dependency in allowed_dependencies
        ):
            return True
        for local_name, local_proof in local_refinements.items():
            if local_name in visited:
                continue
            if re.search(rf"\b{re.escape(local_name)}\b", current_proof):
                if reaches_allowed_dependency(
                    local_proof, visited | frozenset((local_name,))
                ):
                    return True
        return False

    direct_source_proof = (
        "Definition generic_path_binding_sha256" in source
        and "unfold" in proof
        and "dispatch" in proof
        and "extracted_generic" in proof
        and "destruct (" in proof
        and "reflexivity" in proof
    )
    if (
        not direct_source_proof
        and not reaches_allowed_dependency(proof, frozenset((name,)))
    ):
        raise PositiveProofValidationError(
            "positive theorem bypasses the conditional refinement obligations"
        )
    return name, statement, proof


def validate_positive_proof_source(
    plan: ProofPlan, source: str
) -> ValidatedPositiveProof:
    binding = plan.positive_proof_binding
    if binding is None:
        raise PositiveProofValidationError(
            "positive plan lacks a proof evidence bundle"
        )
    if binding.schema_version != POSITIVE_PROOF_BINDING_SCHEMA_VERSION:
        raise PositiveProofValidationError(
            "unsupported positive proof binding schema"
        )
    if binding.predicate_semantics != plan.predicate_semantics:
        raise PositiveProofValidationError(
            "positive proof predicate semantics differ from ProofPlan"
        )
    if re.search(r"\b(?:Admitted|admit|Abort)\b", source):
        raise PositiveProofValidationError(
            "generated positive proof contains an unchecked admission"
        )

    module_match = re.search(r"\bModule\s+(\w+)\s*\.", source)
    if module_match is None:
        raise PositiveProofValidationError(
            "generated positive proof lacks a module"
        )
    module_name = module_match.group(1)

    expected_strings = {
        "source_version": binding.source_version,
        "source_commit": binding.source_commit,
        "source_file": binding.source_file,
        "opcode_name": binding.opcode,
        "family_name": binding.family,
        "deopt_target": binding.deopt_target,
    }
    for name, expected in expected_strings.items():
        if _string_definition(source, name) != expected:
            raise PositiveProofValidationError(
                f"generated proof definition {name} differs from evidence"
            )
    if _nat_definition(source, "source_line") != binding.source_line:
        raise PositiveProofValidationError(
            "generated proof source line differs from evidence"
        )
    if _nat_definition(source, "opcode_number") != binding.opcode_number:
        raise PositiveProofValidationError(
            "generated proof opcode number differs from evidence"
        )

    generated_guards = _optional_string_list_definition(
        source, "guard_conditions"
    )
    expected_guards = tuple(fact[3] for fact in binding.guard_facts)
    if generated_guards is not None and generated_guards != expected_guards:
        raise PositiveProofValidationError(
            "generated proof guard conditions differ from extracted evidence"
        )
    action_metadata = {
        "proof_binding_source_rule_sha256": binding.source_rule_sha256,
        "proof_binding_fast_action_kind": binding.fast_action_kind,
        "proof_binding_fast_action_uop": binding.fast_action_uop,
        "proof_binding_fast_action_helper": binding.fast_action_helper,
        "proof_binding_fast_action_operation": binding.fast_action_operation,
        "proof_binding_fast_action_body_sha256": binding.fast_action_body_sha256,
        "proof_binding_action_precondition_facts_sha256": _sha256_text(
            _canonical_json(binding.action_precondition_facts)
        ),
        "proof_binding_guard_facts_sha256": _sha256_text(
            _canonical_json(binding.guard_facts)
        ),
        "proof_binding_macro_parts_sha256": _sha256_text(
            _canonical_json(binding.macro_parts)
        ),
        "proof_binding_state_counter_access_facts_sha256": _sha256_text(
            _canonical_json(binding.state_counter_access_facts)
        ),
        "proof_binding_predicate_semantics_sha256": _sha256_text(
            _canonical_json(
                [asdict(item) for item in binding.predicate_semantics]
            )
        ),
    }
    for name, expected in action_metadata.items():
        if _string_definition(source, name) != expected:
            raise PositiveProofValidationError(
                f"generated proof definition {name} differs from evidence"
            )
    if plan.goal_directed_proof is None:
        raise PositiveProofValidationError(
            "positive proof lacks a goal-directed proof"
        )
    from .proof_bridges import (
        CapabilityBridgeError,
        bridge_component_kinds,
        rocq_obligation_constructor,
        synthesize_capability_bridge_plan,
        validate_capability_bridge_plan,
    )

    try:
        bridge_plan = synthesize_capability_bridge_plan(
            plan.goal_directed_proof
        )
    except CapabilityBridgeError as error:
        raise PositiveProofValidationError(
            f"positive proof capability bridge is invalid: {error}"
        ) from error
    bridge_errors = validate_capability_bridge_plan(
        plan.goal_directed_proof, bridge_plan
    )
    if bridge_errors:
        raise PositiveProofValidationError(
            "positive proof capability bridge is invalid: "
            + "; ".join(bridge_errors)
        )
    if (
        _string_definition(
            source, "proof_binding_capability_bridge_plan_sha256"
        )
        != bridge_plan.semantic_sha256
    ):
        raise PositiveProofValidationError(
            "generated proof capability bridge plan differs from EffectIR goal"
        )
    bridge_hashes = _optional_string_list_definition(
        source, "proof_binding_capability_bridge_sha256s"
    )
    if bridge_hashes != tuple(
        bridge.semantic_sha256 for bridge in bridge_plan.bridges
    ):
        raise PositiveProofValidationError(
            "generated proof capability bridges differ from selected obligations"
        )
    required_list_names = {
        "guard-sufficiency": "proof_binding_required_guard_obligations",
        "fast-generic-agreement": "proof_binding_required_fast_obligations",
        "effect-free-deopt": "proof_binding_required_deopt_obligations",
    }
    for target, name in required_list_names.items():
        expected_kinds = bridge_component_kinds(bridge_plan, target)
        expected_constructors = tuple(
            rocq_obligation_constructor(kind).rsplit(".", 1)[-1]
            for kind in expected_kinds
        )
        if _obligation_kind_list_definition(source, name) != expected_constructors:
            raise PositiveProofValidationError(
                f"generated proof {target} typed witness differs from EffectIR goal"
            )
    typed_routes = (
        source.count(
            "CPythonEffectBridges.assemble_selected_stage_obligations"
        )
        + source.count(
            "CPythonEffectBridges.expose_selected_stage_obligations"
        )
    )
    if typed_routes != 1:
        raise PositiveProofValidationError(
            "generated proof lacks a unique kernel-visible capability bridge"
        )
    if "CPythonEffectBridges.assemble_stage_obligations" in source:
        raise PositiveProofValidationError(
            "generated proof still uses the untyped compatibility bridge"
        )
    semantic_ids = _optional_string_list_definition(
        source, "proof_binding_predicate_semantic_ids"
    )
    semantic_hashes = _optional_string_list_definition(
        source, "proof_binding_predicate_semantic_sha256s"
    )
    semantic_contexts = _optional_string_list_definition(
        source, "proof_binding_predicate_semantic_contexts"
    )
    if semantic_ids != tuple(
        item.entry_id for item in binding.predicate_semantics
    ):
        raise PositiveProofValidationError(
            "generated predicate semantic ids differ from evidence"
        )
    if semantic_hashes != tuple(
        item.semantic_sha256 for item in binding.predicate_semantics
    ):
        raise PositiveProofValidationError(
            "generated predicate semantic hashes differ from evidence"
        )
    if semantic_contexts != tuple(
        item.source_context for item in binding.predicate_semantics
    ):
        raise PositiveProofValidationError(
            "generated predicate semantic contexts differ from evidence"
        )
    if binding.fact_provenance:
        if not binding.fact_provenance_sha256:
            raise PositiveProofValidationError(
                "positive proof fact provenance has no ledger hash"
            )
        if (
            fact_provenance_sha256(binding.fact_provenance)
            != binding.fact_provenance_sha256
        ):
            raise PositiveProofValidationError(
                "positive proof fact provenance ledger hash is invalid"
            )
        if (
            _string_definition(source, "proof_binding_fact_provenance_sha256")
            != binding.fact_provenance_sha256
        ):
            raise PositiveProofValidationError(
                "generated proof fact provenance hash differs from evidence"
            )
    elif binding.fact_provenance_sha256:
        raise PositiveProofValidationError(
            "positive proof has a provenance hash without a fact ledger"
        )

    for list_name in ("macro_parts", "expanded_parts"):
        values = _optional_string_list_definition(source, list_name)
        if values is not None and values != binding.macro_parts:
            raise PositiveProofValidationError(
                f"generated proof {list_name} differs from extracted evidence"
            )

    semantics = re.search(
        r"\bDefinition\s+extracted_semantics\b.*?:=\s*\{\|(.*?)\|\}\s*\.",
        source,
        re.DOTALL,
    )
    if semantics is not None:
        semantics_body = semantics.group(1)
        for field in (
            "guard :=",
            "fast_path_precondition :=",
            "specialized :=",
            "generic :=",
            "deopt :=",
            "contextual_refinement :=",
        ):
            if field not in semantics_body:
                raise PositiveProofValidationError(
                    f"generated semantics omits {field.removesuffix(' :=')}"
                )
        if re.search(
            r"\bDefinition\s+extracted_proof_obligations\b.*?"
            r"CPythonSpecialization\.ProofObligations",
            source,
            re.DOTALL,
        ) is None:
            raise PositiveProofValidationError(
                "generated proof does not package the three specialization obligations"
            )
    else:
        declarations = _theorem_declarations(source)
        statement_set = tuple(
            _canonical_rocq_term(statement)
            for _, statement, _ in declarations
        )
        required_shapes = (
            any(
                "= true ->" in statement
                and "fast_path_precondition" in statement
                for statement in statement_set
            ),
            any(
                "= true ->" in statement
                and "contextual_refinement" in statement
                and "dispatch" not in statement
                for statement in statement_set
            ),
            any(
                "= false ->" in statement
                and "contextual_refinement" in statement
                for statement in statement_set
            ),
        )
        if not all(required_shapes):
            raise PositiveProofValidationError(
                "generated proof lacks an explicit specialization obligation"
            )

    theorem_name, statement, _ = _positive_dispatch_theorem(
        source, binding.template_id
    )
    qualified_theorem = f"{module_name}.{theorem_name}"
    if re.search(
        rf"\bPrint\s+Assumptions\s+{re.escape(qualified_theorem)}\s*\.",
        source,
        re.DOTALL,
    ) is None:
        raise PositiveProofValidationError(
            "generated proof does not expose the refinement theorem assumptions"
        )

    return ValidatedPositiveProof(
        refinement_theorem=qualified_theorem,
        theorem_statement_sha256=_theorem_sha256(statement),
        evidence_bundle_sha256=positive_evidence_bundle_sha256(binding),
    )


def validate_positive_binding_plan(plan: ProofPlan) -> None:
    binding = plan.positive_proof_binding
    if binding is None:
        raise PositiveProofValidationError(
            "positive plan lacks a proof evidence bundle"
        )
    expected = (
        ("template id", binding.template_id, plan.template_id),
        ("template bindings", binding.template_bindings, plan.template_bindings),
        ("NSIR fingerprint", binding.nsir_fingerprint, plan.nsir_fingerprint),
        ("source version", binding.source_version, plan.source_version),
        ("source commit", binding.source_commit, plan.source_commit),
        ("source file", binding.source_file, plan.source_file),
        ("source line", binding.source_line, plan.source_line),
        ("opcode", binding.opcode, plan.opcode),
        ("opcode number", binding.opcode_number, plan.opcode_number),
        ("obligations", binding.obligations, plan.obligations),
        ("contracts", binding.contracts, plan.contracts),
        ("profile exclusions", binding.profile_exclusions, plan.profile_exclusions),
        ("source evidence", binding.source_evidence, plan.source_evidence),
        ("fact provenance", binding.fact_provenance, plan.fact_provenance),
        (
            "fact provenance hash",
            binding.fact_provenance_sha256,
            plan.fact_provenance_sha256 or "",
        ),
    )
    for label, bundled, planned in expected:
        if bundled != planned:
            raise PositiveProofValidationError(
                f"positive proof {label} differs from ProofPlan"
            )
    if binding.nsir_fingerprint != "nsir-" + binding.nsir_semantic_sha256[:16]:
        raise PositiveProofValidationError(
            "positive proof NSIR fingerprint differs from its semantic digest"
        )
    expected_hash = positive_evidence_bundle_sha256(binding)
    if plan.positive_evidence_bundle_sha256 != expected_hash:
        raise PositiveProofValidationError(
            "positive proof evidence bundle hash differs from ProofPlan"
        )
    if binding.fact_provenance:
        if plan.fact_provenance_validation_status != "passed":
            raise PositiveProofValidationError(
                "positive proof fact provenance was not source-validated"
            )
        if (
            fact_provenance_sha256(binding.fact_provenance)
            != binding.fact_provenance_sha256
        ):
            raise PositiveProofValidationError(
                "positive proof fact provenance hash differs from its ledger"
            )
    elif binding.fact_provenance_sha256:
        raise PositiveProofValidationError(
            "positive proof has a provenance hash without a fact ledger"
        )


def mark_positive_binding_validated(plan: ProofPlan, source: str) -> ProofPlan:
    validate_positive_binding_plan(plan)
    result = validate_positive_proof_source(plan, source)
    return replace(
        plan,
        positive_evidence_bundle_sha256=result.evidence_bundle_sha256,
        positive_theorem_statement_sha256=result.theorem_statement_sha256,
        positive_binding_validation_status="passed",
        positive_refinement_theorem=result.refinement_theorem,
    )
