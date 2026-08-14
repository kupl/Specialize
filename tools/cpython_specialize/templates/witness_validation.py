from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
import re

from ..ir import SpecializationRule
from ..predicate_semantics import PredicateSemanticBinding
from .evidence import ConstructionEvidence
from .schema import FactProvenance, FailureWitnessBinding, ProofPlan
from .fact_provenance import fact_provenance_sha256


FAILURE_WITNESS_BINDING_SCHEMA_VERSION = 3
_ARTIFACT_IDENTITY_PREFIX = "artifact-v1-"
_PARAMETERIZED_MODULE_MARKER = "__artifact_"


class FailureWitnessValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ValidatedFailureAdapter:
    adapter_theorem: str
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


def failure_evidence_bundle_sha256(binding: FailureWitnessBinding) -> str:
    return hashlib.sha256(
        _canonical_json(asdict(binding)).encode("utf-8")
    ).hexdigest()


def build_failure_witness_binding(
    rule: SpecializationRule,
    construction_evidence: ConstructionEvidence,
    *,
    template_id: str,
    template_bindings: tuple[tuple[str, str], ...],
    nsir_fingerprint: str,
    source_evidence: tuple[str, ...],
    fact_provenance: tuple[FactProvenance, ...] = (),
    fact_provenance_sha256: str = "",
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = (),
) -> FailureWitnessBinding:
    required = (
        construction_evidence.failure_witness_theorem,
        construction_evidence.failure_state_predicate,
        construction_evidence.failure_generic_observation,
        construction_evidence.failure_specialized_observation,
    )
    if any(item is None or not item for item in required):
        raise FailureWitnessValidationError(
            "refutation construction evidence is incomplete"
        )
    if construction_evidence.bug_classification is not False:
        raise FailureWitnessValidationError(
            "automatic refutation evidence classified a CPython bug"
        )
    return FailureWitnessBinding(
        schema_version=FAILURE_WITNESS_BINDING_SCHEMA_VERSION,
        template_id=template_id,
        template_bindings=template_bindings,
        nsir_fingerprint=nsir_fingerprint,
        source_version=rule.source.cpython_version,
        source_commit=rule.source.commit,
        source_file=rule.source.file,
        source_line=rule.source.line,
        opcode=rule.name,
        opcode_number=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        construction_variant_id=construction_evidence.variant_id,
        macro_parts=tuple(
            getattr(part, "name", "flush") for part in rule.parts
        ),
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        fast_action_body=rule.fast_action.body,
        source_evidence=source_evidence,
        source_witness_theorem=required[0],
        state_predicate=required[1],
        generic_observation=required[2],
        specialized_observation=required[3],
        bug_classification=False,
        fact_provenance=fact_provenance,
        fact_provenance_sha256=fact_provenance_sha256,
        predicate_semantics=predicate_semantics,
    )


def _canonical_rocq_term(value: str) -> str:
    return " ".join(value.split()).removesuffix(".").rstrip()


def _theorem_sha256(statement: str) -> str:
    return hashlib.sha256(
        _canonical_rocq_term(statement).encode("utf-8")
    ).hexdigest()


def _decode_rocq_string(value: str) -> str:
    return value.replace('""', '"')


def _string_definition(source: str, name: str) -> str:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:\s*string\s*:=\s*"
        r'"((?:[^"]|"")*)"\s*\.',
        source,
    )
    if match is None:
        raise FailureWitnessValidationError(
            f"generated adapter lacks string definition {name}"
        )
    return _decode_rocq_string(match.group(1))


def _nat_definition(source: str, name: str) -> int:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:\s*nat\s*:=\s*(\d+)\s*\.",
        source,
    )
    if match is None:
        raise FailureWitnessValidationError(
            f"generated adapter lacks nat definition {name}"
        )
    return int(match.group(1))


def _string_list_definition(source: str, name: str) -> tuple[str, ...]:
    match = re.search(
        rf"\bDefinition\s+{re.escape(name)}\s*:\s*list\s+string\s*:=\s*"
        r"(\[.*?\])\s*\.",
        source,
        re.DOTALL,
    )
    if match is None:
        raise FailureWitnessValidationError(
            f"generated adapter lacks string-list definition {name}"
        )
    return tuple(
        _decode_rocq_string(item)
        for item in re.findall(r'"((?:[^"]|"")*)"', match.group(1))
    )


def _expected_adapter(binding: FailureWitnessBinding) -> tuple[str, str, str]:
    if binding.construction_variant_id in {
        "keyword-bound-missing-recursion",
        "keyword-bound-missing-recursion-implicit-stack",
    }:
        return (
            "CallKwBoundMethodFailureExtracted",
            "CallKwBoundMethodConstructionExtracted",
            """
              guard_call_kw_bound_method bound_method_recursion_counterexample = true /\\
              ~ contextual_refinement
                  (specialized_call_kw_bound_method bound_method_recursion_counterexample)
                  (generic_call_kw bound_method_recursion_counterexample)
            """,
        )
    if binding.construction_variant_id == "extended-python-missing-recursion":
        return (
            "CallExPyFailureExtracted",
            "CallExConstructionExtracted",
            """
              ex_source_precondition ex_recursion_counterexample /\\
              ex_frame_contract ex_recursion_counterexample /\\
              guard_call_ex_py ex_recursion_counterexample = true /\\
              ~ contextual_refinement
                  (specialized_call_ex_py ex_recursion_counterexample)
                  (generic_call_ex ex_recursion_counterexample)
            """,
        )
    raise FailureWitnessValidationError(
        "unsupported failure-witness construction variant"
    )


def _validated_adapter_module(
    plan: ProofPlan,
    *,
    expected_module: str,
    actual_module: str,
) -> str:
    if plan.generated_rocq is None:
        raise FailureWitnessValidationError(
            "generated failure adapter has no artifact path"
        )
    emitted_module = Path(plan.generated_rocq).stem
    if actual_module != emitted_module:
        raise FailureWitnessValidationError(
            "generated failure adapter module differs from its artifact path"
        )
    if actual_module == expected_module:
        return actual_module

    parameterized_prefix = expected_module + _PARAMETERIZED_MODULE_MARKER
    identity = plan.artifact_identity
    if (
        identity is None
        or not identity.startswith(_ARTIFACT_IDENTITY_PREFIX)
        or not actual_module.startswith(parameterized_prefix)
    ):
        raise FailureWitnessValidationError(
            "generated failure adapter module does not match its structural variant"
        )
    token = identity.removeprefix(_ARTIFACT_IDENTITY_PREFIX)
    if not token or actual_module != parameterized_prefix + token:
        raise FailureWitnessValidationError(
            "parameterized failure adapter module differs from its artifact identity"
        )
    return actual_module


def validate_failure_witness_source(
    plan: ProofPlan, source: str
) -> ValidatedFailureAdapter:
    binding = plan.failure_witness_binding
    if binding is None:
        raise FailureWitnessValidationError(
            "refutation plan lacks a failure-witness evidence bundle"
        )
    if binding.schema_version != FAILURE_WITNESS_BINDING_SCHEMA_VERSION:
        raise FailureWitnessValidationError(
            "unsupported failure-witness binding schema"
        )
    if binding.predicate_semantics != plan.predicate_semantics:
        raise FailureWitnessValidationError(
            "failure-witness predicate semantics differ from ProofPlan"
        )
    expected_predicate_semantics_sha256 = _sha256_text(
        _canonical_json(
            [asdict(item) for item in binding.predicate_semantics]
        )
    )
    if (
        _string_definition(
            source, "proof_binding_predicate_semantics_sha256"
        )
        != expected_predicate_semantics_sha256
    ):
        raise FailureWitnessValidationError(
            "generated failure adapter predicate semantics hash differs from evidence"
        )
    if (
        _string_list_definition(
            source, "proof_binding_predicate_semantic_ids"
        )
        != tuple(item.entry_id for item in binding.predicate_semantics)
    ):
        raise FailureWitnessValidationError(
            "generated failure adapter predicate semantic ids differ from evidence"
        )
    if (
        _string_list_definition(
            source, "proof_binding_predicate_semantic_sha256s"
        )
        != tuple(item.semantic_sha256 for item in binding.predicate_semantics)
    ):
        raise FailureWitnessValidationError(
            "generated failure adapter predicate semantic hashes differ from evidence"
        )
    if (
        _string_list_definition(
            source, "proof_binding_predicate_semantic_contexts"
        )
        != tuple(item.source_context for item in binding.predicate_semantics)
    ):
        raise FailureWitnessValidationError(
            "generated failure adapter predicate semantic contexts differ from evidence"
        )
    expected_module, construction_module, expected_statement = _expected_adapter(
        binding
    )
    module_match = re.search(r"\bModule\s+(\w+)\s*\.", source)
    if module_match is None:
        raise FailureWitnessValidationError(
            "generated failure adapter lacks a module"
        )
    actual_module = _validated_adapter_module(
        plan,
        expected_module=expected_module,
        actual_module=module_match.group(1),
    )

    expected_strings = {
        "source_version": binding.source_version,
        "source_commit": binding.source_commit,
        "source_file": binding.source_file,
        "opcode_name": binding.opcode,
        "family_name": binding.family,
        "deopt_target": binding.deopt_target,
        "witness_state_predicate": binding.state_predicate,
        "generic_observation": binding.generic_observation,
        "specialized_observation": binding.specialized_observation,
    }
    for name, expected in expected_strings.items():
        if _string_definition(source, name) != expected:
            raise FailureWitnessValidationError(
                f"generated adapter definition {name} differs from evidence"
            )
    if _nat_definition(source, "source_line") != binding.source_line:
        raise FailureWitnessValidationError(
            "generated adapter source line differs from evidence"
        )
    if _nat_definition(source, "opcode_number") != binding.opcode_number:
        raise FailureWitnessValidationError(
            "generated adapter opcode number differs from evidence"
        )
    if binding.fact_provenance:
        if not binding.fact_provenance_sha256:
            raise FailureWitnessValidationError(
                "failure-witness fact provenance has no ledger hash"
            )
        if (
            fact_provenance_sha256(binding.fact_provenance)
            != binding.fact_provenance_sha256
        ):
            raise FailureWitnessValidationError(
                "failure-witness fact provenance ledger hash is invalid"
            )
        if (
            _string_definition(source, "proof_binding_fact_provenance_sha256")
            != binding.fact_provenance_sha256
        ):
            raise FailureWitnessValidationError(
                "generated failure adapter fact provenance hash differs from evidence"
            )
    elif binding.fact_provenance_sha256:
        raise FailureWitnessValidationError(
            "failure-witness has a provenance hash without a fact ledger"
        )
    if _string_list_definition(source, "macro_parts") != binding.macro_parts:
        raise FailureWitnessValidationError(
            "generated adapter macro parts differ from evidence"
        )
    if (
        _string_list_definition(source, "guard_conditions")
        != binding.guard_conditions
    ):
        raise FailureWitnessValidationError(
            "generated adapter guards differ from evidence"
        )
    if re.search(
        r"\bDefinition\s+bug_classification\s*:\s*bool\s*:=\s*false\s*\.",
        source,
    ) is None or binding.bug_classification:
        raise FailureWitnessValidationError(
            "generated adapter must keep bug_classification false"
        )
    if any(
        "py_recursion_remaining <= 1" in guard
        for guard in binding.guard_conditions
    ):
        raise FailureWitnessValidationError(
            "failure-witness evidence unexpectedly contains a recursion guard"
        )
    if (
        "py_recursion_remaining --" not in binding.fast_action_body
        or "_PUSH_FRAME" not in binding.macro_parts
    ):
        raise FailureWitnessValidationError(
            "failure-witness evidence lacks unchecked frame accounting"
        )

    theorem_match = re.search(
        r"\bTheorem\s+extracted_failure_region\s*:(.*?)"
        r"\bProof\s*\.\s*exact\s+([\w.]+)\s*\.\s*Qed\s*\.",
        source,
        re.DOTALL,
    )
    if theorem_match is None:
        raise FailureWitnessValidationError(
            "generated adapter lacks the expected failure-region theorem"
        )
    statement, proof_term = theorem_match.groups()
    if _canonical_rocq_term(statement) != _canonical_rocq_term(expected_statement):
        raise FailureWitnessValidationError(
            "generated failure theorem statement differs from the structural claim"
        )
    expected_source_module, separator, expected_source_term = (
        binding.source_witness_theorem.rpartition(".")
    )
    if not separator or expected_source_module != construction_module:
        raise FailureWitnessValidationError(
            "source witness theorem is not owned by the expected construction module"
        )
    if proof_term not in (
        expected_source_term,
        binding.source_witness_theorem,
    ):
        raise FailureWitnessValidationError(
            "generated adapter proves the claim with a different source theorem"
        )
    import_match = re.search(
        r"From\s+CRIS\.cpython_call\.generated\s+Require\s+Import\s+(\w+)\s*\.",
        source,
    )
    if actual_module == expected_module:
        expected_construction_import = construction_module
    else:
        suffix = actual_module.removeprefix(expected_module)
        expected_construction_import = construction_module + suffix
    if (
        import_match is None
        or import_match.group(1) != expected_construction_import
    ):
        raise FailureWitnessValidationError(
            "generated adapter imports a different construction certificate"
        )

    bundle_hash = failure_evidence_bundle_sha256(binding)
    return ValidatedFailureAdapter(
        adapter_theorem=f"{actual_module}.extracted_failure_region",
        theorem_statement_sha256=_theorem_sha256(statement),
        evidence_bundle_sha256=bundle_hash,
    )


def validate_failure_binding_plan(plan: ProofPlan) -> None:
    binding = plan.failure_witness_binding
    if binding is None:
        raise FailureWitnessValidationError(
            "refutation plan lacks a failure-witness evidence bundle"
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
        ("source evidence", binding.source_evidence, plan.source_evidence),
        ("fact provenance", binding.fact_provenance, plan.fact_provenance),
        (
            "fact provenance hash",
            binding.fact_provenance_sha256,
            plan.fact_provenance_sha256 or "",
        ),
        (
            "failure predicate",
            binding.state_predicate,
            plan.failure_state_predicate,
        ),
        (
            "generic observation",
            binding.generic_observation,
            plan.failure_generic_observation,
        ),
        (
            "specialized observation",
            binding.specialized_observation,
            plan.failure_specialized_observation,
        ),
    )
    for label, bundled, planned in expected:
        if bundled != planned:
            raise FailureWitnessValidationError(
                f"failure-witness {label} differs from ProofPlan"
            )
    expected_hash = failure_evidence_bundle_sha256(binding)
    if plan.failure_evidence_bundle_sha256 != expected_hash:
        raise FailureWitnessValidationError(
            "failure-witness evidence bundle hash differs from ProofPlan"
        )
    if binding.fact_provenance:
        if plan.fact_provenance_validation_status != "passed":
            raise FailureWitnessValidationError(
                "failure-witness fact provenance was not source-validated"
            )
        if (
            fact_provenance_sha256(binding.fact_provenance)
            != binding.fact_provenance_sha256
        ):
            raise FailureWitnessValidationError(
                "failure-witness fact provenance hash differs from its ledger"
            )
    elif binding.fact_provenance_sha256:
        raise FailureWitnessValidationError(
            "failure-witness has a provenance hash without a fact ledger"
        )


def mark_failure_binding_validated(plan: ProofPlan, source: str) -> ProofPlan:
    result = validate_failure_witness_source(plan, source)
    return replace(
        plan,
        failure_evidence_bundle_sha256=result.evidence_bundle_sha256,
        failure_theorem_statement_sha256=result.theorem_statement_sha256,
        failure_binding_validation_status="passed",
        failure_adapter_theorem=result.adapter_theorem,
    )
