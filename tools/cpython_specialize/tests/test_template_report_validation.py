from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from tools.cpython_specialize.effect_ir import (
    PROOF_EFFECT_IR_SCHEMA_VERSION,
    Effect,
    EffectKind,
    EffectPhase,
    ProofEffectIR,
    identified_effects,
)
from tools.cpython_specialize.rocq_codegen import (
    _bind_kernel_visible_capability_bridge,
    _capability_bridge_metadata,
)
from tools.cpython_specialize.templates.discovery import DiscoveryInventory
from tools.cpython_specialize.templates.manifest import (
    OBSERVATION_BOUNDARY_ID,
    PROOF_PROFILE_ID,
    RunManifest,
    canonical_json,
    selected_contracts_hash,
    sha256_file,
    sha256_text,
)
from tools.cpython_specialize.templates.schema import (
    ContractRequirement,
    ExtractionStatus,
    FactProvenance,
    FailureWitnessBinding,
    FAILURE_MODEL_ID,
    GOAL_SYNTHESIS_SCHEMA_VERSION,
    MatchStatus,
    PositiveProofBinding,
    PROOF_PLAN_SCHEMA_VERSION,
    ProofPlan,
    ProofClaimKind,
    ProofStatus,
    RuntimeReproductionStatus,
    SourceSpanBinding,
    TrustStatus,
    GoalDirectedProof,
    GoalSynthesisStatus,
)
from tools.cpython_specialize.templates.proof_synthesis import (
    CONDITIONAL_DISPATCH_SCHEMA,
    CONDITIONAL_DISPATCH_THEOREM,
    OBSERVATION_REFUTATION_SCHEMA,
    OBSERVATION_REFUTATION_THEOREM,
    synthesize_proof_goal,
)
from tools.cpython_specialize.templates.proof_bridges import (
    synthesize_capability_bridge_plan,
)
from tools.cpython_specialize.templates.goal_soundness import soundness_for_goal
from tools.cpython_specialize.templates.fact_provenance import (
    fact_provenance_sha256,
)
from tools.cpython_specialize.templates.witness_validation import (
    FailureWitnessValidationError,
    failure_evidence_bundle_sha256,
    mark_failure_binding_validated,
)
from tools.cpython_specialize.templates.proof_validation import (
    mark_positive_binding_validated,
    positive_evidence_bundle_sha256,
)
from tools.cpython_specialize.templates.validation import validation_errors
from tools.cpython_specialize.templates.pipeline import (
    mark_kernel_failure_region,
    mark_kernel_proved,
)
from tools.cpython_specialize.templates.kernel_binding import (
    mark_kernel_binding_validated,
)
from tools.cpython_specialize.templates.parameterized_artifacts import (
    artifact_identity_for_plan,
)
from tools.cpython_specialize.templates.contracts import PROFILE_EXCLUSIONS


class TemplateReportValidationTests(unittest.TestCase):
    def _goal(self, claim: ProofClaimKind) -> GoalDirectedProof:
        refutation = claim is ProofClaimKind.REFINEMENT_REFUTATION
        if not refutation:
            effects = identified_effects((
                Effect(
                    EffectKind.SPECIALIZED_TRANSITION,
                    EffectPhase.SPECIALIZED,
                    "fast",
                    relation="synthetic",
                ),
                Effect(
                    EffectKind.GENERIC_TRANSITION,
                    EffectPhase.GENERIC,
                    "generic",
                    relation="synthetic",
                ),
                Effect(
                    EffectKind.GUARD_PREDICATE,
                    EffectPhase.GUARD,
                    "guard",
                    relation="synthetic",
                ),
                Effect(
                    EffectKind.DEOPT,
                    EffectPhase.SPECIALIZED,
                    "deopt",
                    relation="guard-failure",
                ),
                Effect(
                    EffectKind.PURE_ACTION,
                    EffectPhase.SPECIALIZED,
                    "observation",
                    relation="pure",
                ),
            ))
            return synthesize_proof_goal(ProofEffectIR(
                schema_version=PROOF_EFFECT_IR_SCHEMA_VERSION,
                effects=effects,
            ))
        return GoalDirectedProof(
            schema_version=GOAL_SYNTHESIS_SCHEMA_VERSION,
            status=GoalSynthesisStatus.READY,
            proof_schema_id=(
                OBSERVATION_REFUTATION_SCHEMA
                if refutation
                else CONDITIONAL_DISPATCH_SCHEMA
            ),
            claim_kind=claim,
            capabilities=(),
            obligations=(),
            semantic_contract_schema_ids=(),
            composition_theorem=(
                OBSERVATION_REFUTATION_THEOREM
                if refutation
                else CONDITIONAL_DISPATCH_THEOREM
            ),
            semantic_sha256="9" * 64,
        )

    def _fact_provenance(self) -> tuple[FactProvenance, ...]:
        span = SourceSpanBinding(
            source_file="Python/bytecodes.c",
            start_line=1,
            end_line=1,
            content_sha256="6" * 64,
        )
        binding_hashes = {
            "rule.payload": "c" * 64,
            "nsir.payload": "e" * 64,
            "nsir.semantic": "b" * 64,
            "predicate_semantics": (
                "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
            ),
        }
        paths = (
            "nsir.payload",
            "nsir.semantic",
            "predicate_semantics",
            "rule.deopt",
            "rule.exits",
            "rule.family",
            "rule.fast_action",
            "rule.guards",
            "rule.macro_parts",
            "rule.payload",
            "rule.runtime_effects",
            "rule.source_identity",
            "source_evidence[0]",
        )
        return tuple(
            FactProvenance(
                fact_path=path,
                origin="source-derived",
                value_sha256=binding_hashes.get(path, "5" * 64),
                source_spans=(span,),
            )
            for path in paths
        )

    def _bind_kernel_dependency(
        self, plan: ProofPlan, root: Path
    ) -> ProofPlan:
        assert plan.generated_rocq is not None
        assert plan.kernel_artifact is not None
        generated_kernel = Path(plan.generated_rocq).with_suffix(".vo")
        generated_kernel_path = root / generated_kernel
        generated_kernel_path.parent.mkdir(parents=True, exist_ok=True)
        if not generated_kernel_path.exists():
            generated_kernel_path.write_bytes(b"generated theorem kernel artifact")
        dependencies = f"./{plan.kernel_artifact}: ./{generated_kernel}\n"
        assert plan.goal_directed_proof is not None
        soundness = soundness_for_goal(plan.goal_directed_proof)
        theorem_source = root / soundness.theorem_source
        theorem_source.parent.mkdir(parents=True, exist_ok=True)
        theorem_name = soundness.theorem_name.rpartition(".")[-1]
        theorem_source.write_text(
            f"Theorem {theorem_name} : True. Proof. exact I. Qed.\n"
        )
        theorem_kernel = root / soundness.dependency_kernel_artifact
        theorem_kernel.parent.mkdir(parents=True, exist_ok=True)
        theorem_kernel.write_bytes(b"generic goal theorem")
        dependencies += (
            f"./{generated_kernel}: "
            f"./{soundness.dependency_kernel_artifact}\n"
        )
        (root / ".Makefile.coq.d").write_text(dependencies)
        return mark_kernel_binding_validated(plan, root)

    def _synthetic_bound(self, plan: ProofPlan) -> ProofPlan:
        assert plan.generated_rocq is not None
        assert plan.kernel_artifact is not None
        generated_kernel = str(Path(plan.generated_rocq).with_suffix(".vo"))
        assert plan.goal_directed_proof is not None
        goal_kernel = soundness_for_goal(
            plan.goal_directed_proof
        ).dependency_kernel_artifact
        return replace(
            plan,
            generated_kernel_artifact=generated_kernel,
            generated_kernel_artifact_sha256="3" * 64,
            kernel_dependency_path=(
                plan.kernel_artifact,
                generated_kernel,
            ),
            kernel_dependency_path_sha256="4" * 64,
            goal_kernel_dependency_path=(generated_kernel, goal_kernel),
            goal_kernel_dependency_path_sha256="8" * 64,
            kernel_binding_validation_status="passed",
        )

    def _plan(self) -> ProofPlan:
        return ProofPlan(
            schema_version=PROOF_PLAN_SCHEMA_VERSION,
            opcode="SYNTHETIC_RULE",
            opcode_number=65535,
            source_version="3.test",
            source_commit="a" * 40,
            source_file="Python/bytecodes.c",
            source_line=1,
            nsir_fingerprint="nsir-" + "b" * 16,
            template_id="pure.exact-float-binary.v1",
            template_bindings=(),
            extraction_status=ExtractionStatus.OK,
            match_status=MatchStatus.UNIQUE,
            proof_status=ProofStatus.OPEN,
            trust_status=TrustStatus.CONTRACT_REQUIRED,
            obligations=("guard-sufficiency",),
            contracts=(),
            profile_exclusions=(),
            source_evidence=("Python/bytecodes.c:1",),
            diagnostics=("contract approval pending",),
            rocq_backend="synthetic",
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=ProofClaimKind.REFINEMENT,
            goal_directed_proof=self._goal(ProofClaimKind.REFINEMENT),
        )

    def _positive_source(self) -> str:
        goal = self._goal(ProofClaimKind.REFINEMENT)
        provenance_sha256 = fact_provenance_sha256(self._fact_provenance())
        bridge_metadata = _capability_bridge_metadata(goal)
        source = '''From Stdlib Require Import List String.
Module SyntheticPositiveExtracted.
__BRIDGE_METADATA__
Definition proof_binding_source_rule_sha256 : string := "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc".
Definition proof_binding_fast_action_kind : string := "uop".
Definition proof_binding_fast_action_uop : string := "_FAST".
Definition proof_binding_fast_action_helper : string := "".
Definition proof_binding_fast_action_operation : string := "".
Definition proof_binding_fast_action_body_sha256 : string := "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd".
Definition proof_binding_action_precondition_facts_sha256 : string := "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
Definition proof_binding_guard_facts_sha256 : string := "c19c6785b755e4ac4cafc5d02af04271295a0c822628821f5abbcee241e01efd".
Definition proof_binding_macro_parts_sha256 : string := "a4f674f6a0270adb6fbb4ac5465e283cfc2296a4d38a0661579b61ca7eacd1d4".
Definition proof_binding_state_counter_access_facts_sha256 : string := "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
Definition proof_binding_predicate_semantic_ids : list string := [].
Definition proof_binding_predicate_semantic_sha256s : list string := [].
Definition proof_binding_predicate_semantic_contexts : list string := [].
Definition proof_binding_predicate_semantics_sha256 : string := "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
Definition proof_binding_fact_provenance_sha256 : string := "__PROVENANCE_SHA256__".
Definition source_version : string := "3.test".
Definition source_commit : string := "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".
Definition source_file : string := "Python/bytecodes.c".
Definition source_line : nat := 1.
Definition opcode_name : string := "SYNTHETIC_RULE".
Definition opcode_number : nat := 65535.
Definition family_name : string := "SYNTHETIC".
Definition deopt_target : string := "SYNTHETIC".
Definition guard_conditions : list string := ["is exact"].
Definition fast_uop : string := "_FAST".
Definition extracted_semantics : CPythonSpecialization.Semantics :=
  {| CPythonSpecialization.State := State;
     CPythonSpecialization.Outcome := Outcome;
     CPythonSpecialization.guard := extracted_guard;
     CPythonSpecialization.fast_path_precondition := extracted_precondition;
     CPythonSpecialization.specialized := extracted_specialized;
     CPythonSpecialization.generic := extracted_generic;
     CPythonSpecialization.deopt := extracted_deopt;
     CPythonSpecialization.contextual_refinement := contextual_refinement |}.
Definition extracted_proof_obligations :
  CPythonSpecialization.ProofObligations extracted_semantics.
Proof.
  apply (CPythonEffectBridges.expose_selected_stage_obligations
    __CAPABILITY_BRIDGE_GUARD_OBLIGATIONS__
    __CAPABILITY_BRIDGE_FAST_OBLIGATIONS__
    __CAPABILITY_BRIDGE_DEOPT_OBLIGATIONS__).
  exact obligations.
Defined.
Theorem extracted_conditional_contextual_refinement :
  forall input,
    contextual_refinement
      (CPythonSpecialization.dispatch extracted_semantics input)
      (extracted_generic input).
Proof.
  exact (CPythonSpecialization.conditional_contextual_refinement
    extracted_semantics extracted_proof_obligations).
Qed.
End SyntheticPositiveExtracted.
Print Assumptions
  SyntheticPositiveExtracted.extracted_conditional_contextual_refinement.
'''.replace("__PROVENANCE_SHA256__", provenance_sha256).replace(
            "__BRIDGE_METADATA__", bridge_metadata
        )
        return _bind_kernel_visible_capability_bridge(source, goal)

    def _validated_positive_plan(self) -> ProofPlan:
        obligations = (
            "guard-sufficiency",
            "fast-generic-agreement",
            "effect-free-deopt",
            "conditional-dispatch-refinement",
        )
        base = replace(
            self._plan(),
            trust_status=TrustStatus.SOURCE_DERIVED,
            obligations=obligations,
            generated_rocq="generated.v",
            generated_rocq_sha256=sha256_text(self._positive_source()),
            kernel_artifact="proof.vo",
            fact_provenance=self._fact_provenance(),
            fact_provenance_sha256=fact_provenance_sha256(
                self._fact_provenance()
            ),
            fact_provenance_validation_status="passed",
        )
        base = replace(
            base, artifact_identity=artifact_identity_for_plan(base)
        )
        binding = PositiveProofBinding(
            schema_version=5,
            template_id=base.template_id or "",
            template_bindings=base.template_bindings,
            nsir_fingerprint=base.nsir_fingerprint,
            nsir_semantic_sha256="b" * 64,
            nsir_payload_sha256="e" * 64,
            source_rule_sha256="c" * 64,
            source_version=base.source_version,
            source_commit=base.source_commit,
            source_file=base.source_file,
            source_line=base.source_line,
            opcode=base.opcode,
            opcode_number=base.opcode_number,
            family="SYNTHETIC",
            deopt_target="SYNTHETIC",
            macro_parts=("_FAST",),
            guard_facts=(("_GUARD", "deopt", "Exact", "is exact", "[0]", "[\"0\"]"),),
            fast_action_kind="uop",
            fast_action_uop="_FAST",
            fast_action_helper="",
            fast_action_operation="",
            fast_action_body_sha256="d" * 64,
            action_precondition_facts=(),
            obligations=obligations,
            contracts=base.contracts,
            profile_exclusions=base.profile_exclusions,
            source_evidence=base.source_evidence,
            fact_provenance=base.fact_provenance,
            fact_provenance_sha256=base.fact_provenance_sha256 or "",
        )
        base = replace(
            base,
            positive_proof_binding=binding,
            positive_evidence_bundle_sha256=(
                positive_evidence_bundle_sha256(binding)
            ),
        )
        return mark_positive_binding_validated(base, self._positive_source())

    def _discovery(self) -> DiscoveryInventory:
        return DiscoveryInventory(
            schema_version=1,
            status="ok",
            selection_mode="all-discovered",
            source_version="3.test",
            source_commit="a" * 40,
            discovered=("SYNTHETIC_RULE",),
            selected=("SYNTHETIC_RULE",),
            reported=("SYNTHETIC_RULE",),
        )

    def _failure_source(self) -> str:
        provenance_sha256 = fact_provenance_sha256(self._fact_provenance())
        return '''From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted.
Module CallKwBoundMethodFailureExtracted.
Definition proof_binding_predicate_semantic_ids : list string := [].
Definition proof_binding_predicate_semantic_sha256s : list string := [].
Definition proof_binding_predicate_semantic_contexts : list string := [].
Definition proof_binding_predicate_semantics_sha256 : string := "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
Definition proof_binding_fact_provenance_sha256 : string := "__PROVENANCE_SHA256__".
Definition source_version : string := "3.test".
Definition source_commit : string := "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".
Definition source_file : string := "Python/bytecodes.c".
Definition source_line : nat := 1.
Definition opcode_name : string := "SYNTHETIC_RULE".
Definition opcode_number : nat := 65535.
Definition family_name : string := "CALL_KW".
Definition deopt_target : string := "CALL_KW".
Definition macro_parts : list string := ["_PUSH_FRAME"].
Definition guard_conditions : list string := ["exact bound method"].
Definition witness_state_predicate : string := "explicit witness state".
Definition generic_observation : string := "generic exception".
Definition specialized_observation : string := "specialized frame entry".
Definition bug_classification : bool := false.
Theorem extracted_failure_region :
  guard_call_kw_bound_method bound_method_recursion_counterexample = true /\\
  ~ contextual_refinement
      (specialized_call_kw_bound_method bound_method_recursion_counterexample)
      (generic_call_kw bound_method_recursion_counterexample).
Proof. exact source_call_kw_bound_method_refinement_refuted. Qed.
End CallKwBoundMethodFailureExtracted.
'''.replace("__PROVENANCE_SHA256__", provenance_sha256)

    def _validated_refutation_plan(self) -> ProofPlan:
        base = replace(
            self._plan(),
            template_id="call.frame-entry-missing-recursion-guard.v1",
            trust_status=TrustStatus.SOURCE_DERIVED,
            claim_kind=ProofClaimKind.REFINEMENT_REFUTATION,
            goal_directed_proof=self._goal(
                ProofClaimKind.REFINEMENT_REFUTATION
            ),
            generated_rocq="CallKwBoundMethodFailureExtracted.v",
            generated_rocq_sha256=sha256_text(self._failure_source()),
            kernel_artifact="kernel.vo",
            fact_provenance=self._fact_provenance(),
            fact_provenance_sha256=fact_provenance_sha256(
                self._fact_provenance()
            ),
            fact_provenance_validation_status="passed",
            failure_state_predicate="explicit witness state",
            failure_generic_observation="generic exception",
            failure_specialized_observation="specialized frame entry",
        )
        base = replace(
            base, artifact_identity=artifact_identity_for_plan(base)
        )
        binding = FailureWitnessBinding(
            schema_version=3,
            template_id=base.template_id or "",
            template_bindings=base.template_bindings,
            nsir_fingerprint=base.nsir_fingerprint,
            source_version=base.source_version,
            source_commit=base.source_commit,
            source_file=base.source_file,
            source_line=base.source_line,
            opcode=base.opcode,
            opcode_number=base.opcode_number,
            family="CALL_KW",
            deopt_target="CALL_KW",
            construction_variant_id="keyword-bound-missing-recursion",
            macro_parts=("_PUSH_FRAME",),
            guard_conditions=("exact bound method",),
            fast_action_body="tstate -> py_recursion_remaining --; _PUSH_FRAME",
            source_evidence=base.source_evidence,
            source_witness_theorem=(
                "CallKwBoundMethodConstructionExtracted."
                "source_call_kw_bound_method_refinement_refuted"
            ),
            state_predicate=base.failure_state_predicate or "",
            generic_observation=base.failure_generic_observation or "",
            specialized_observation=base.failure_specialized_observation or "",
            bug_classification=False,
            fact_provenance=base.fact_provenance,
            fact_provenance_sha256=base.fact_provenance_sha256 or "",
        )
        base = replace(
            base,
            failure_witness_binding=binding,
            failure_evidence_bundle_sha256=(
                failure_evidence_bundle_sha256(binding)
            ),
        )
        return mark_failure_binding_validated(base, self._failure_source())

    def _manifest(
        self, plan: ProofPlan, *, kernel_check_requested: bool = False
    ) -> RunManifest:
        manifest = RunManifest(
            schema_version=2,
            run_id="",
            selection_mode="all-discovered",
            kernel_check_requested=kernel_check_requested,
            command_profile=(
                "python",
                "-m",
                "tools.cpython_specialize.templates.cli",
                "--all-discovered",
                *(("--kernel-check",) if kernel_check_requested else ()),
            ),
            source_version="3.test",
            source_commit="a" * 40,
            source_tracked_dirty=False,
            source_analyzer_sha256="c" * 64,
            project_revision="d" * 40,
            project_tracked_dirty=False,
            proof_implementation_sha256="e" * 64,
            template_registry_sha256="f" * 64,
            contract_registry_sha256="1" * 64,
            semantic_backend_sha256="0" * 64,
            selected_contracts_sha256=selected_contracts_hash((plan,)),
            proof_profile_id=PROOF_PROFILE_ID,
            proof_profile_sha256=sha256_text(canonical_json([])),
            observation_boundary_id=OBSERVATION_BOUNDARY_ID,
            cris_revision="2" * 40,
            cris_tracked_dirty=False,
            rocq_version="The Rocq Prover, version test",
            python_version="3.test",
        )
        return replace(manifest, run_id=manifest.expected_run_id())

    def test_valid_open_obligation_is_accepted(self) -> None:
        plan = self._plan()
        with tempfile.TemporaryDirectory() as temporary:
            errors = validation_errors(
                (plan,),
                self._discovery(),
                self._manifest(plan),
                artifact_root=Path(temporary),
            )
        self.assertEqual(errors, ())

    def test_proved_requires_kernel_acceptance_and_hashes(self) -> None:
        plan = replace(self._plan(), proof_status=ProofStatus.PROVED)
        with tempfile.TemporaryDirectory() as temporary:
            errors = validation_errors(
                (plan,),
                self._discovery(),
                self._manifest(plan, kernel_check_requested=True),
                artifact_root=Path(temporary),
            )
        self.assertTrue(any("passed kernel check" in error for error in errors))
        self.assertTrue(any("kernel checker" in error for error in errors))

    def test_kernel_checked_artifacts_are_content_addressed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated.v"
            kernel = root / "proof.vo"
            generated.write_text(self._positive_source())
            kernel.write_bytes(b"kernel artifact")
            plan = self._bind_kernel_dependency(
                self._validated_positive_plan(), root
            )
            plan = mark_kernel_proved(
                plan,
                kernel_artifact_sha256=sha256_file(kernel),
                kernel_checker="The Rocq Prover, version test",
            )
            manifest = self._manifest(plan, kernel_check_requested=True)
            self.assertEqual(
                validation_errors(
                    (plan,),
                    self._discovery(),
                    manifest,
                    artifact_root=root,
                ),
                (),
            )
            generated.write_text("mutated\n")
            errors = validation_errors(
                (plan,),
                self._discovery(),
                manifest,
                artifact_root=root,
            )
            self.assertTrue(any("generated Rocq hash mismatch" in e for e in errors))

    def test_artifact_identity_is_bound_to_source_and_nsir(self) -> None:
        base = self._validated_positive_plan()
        changed = replace(base, artifact_identity="artifact-v1-" + "0" * 20)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated.v").write_text(self._positive_source())
            errors = validation_errors(
                (changed,),
                self._discovery(),
                self._manifest(changed),
                artifact_root=root,
            )
        self.assertTrue(
            any("artifact identity differs from source/NSIR" in e for e in errors)
        )

        stale = replace(base, source_line=2)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated.v").write_text(self._positive_source())
            errors = validation_errors(
                (stale,),
                self._discovery(),
                self._manifest(stale),
                artifact_root=root,
            )
        self.assertTrue(
            any("artifact identity differs from source/NSIR" in e for e in errors)
        )

    def test_impossible_status_combinations_fail_closed(self) -> None:
        base = self._plan()
        cases = (
            replace(
                base,
                match_status=MatchStatus.UNSUPPORTED,
                proof_status=ProofStatus.PROVED,
            ),
            replace(
                base,
                proof_status=ProofStatus.NOT_RUN,
                trust_status=TrustStatus.CONTRACTS_USED,
            ),
            replace(
                base,
                proof_status=ProofStatus.FAILURE_REGION,
                trust_status=TrustStatus.SOURCE_DERIVED,
            ),
        )
        for plan in cases:
            with self.subTest(plan=plan):
                with tempfile.TemporaryDirectory() as temporary:
                    errors = validation_errors(
                        (plan,),
                        self._discovery(),
                        self._manifest(plan, kernel_check_requested=True),
                        artifact_root=Path(temporary),
                    )
                self.assertNotEqual(errors, ())

    def test_manifest_binds_selected_contract_set(self) -> None:
        plan = self._plan()
        manifest = replace(
            self._manifest(plan), selected_contracts_sha256="0" * 64
        )
        manifest = replace(manifest, run_id=manifest.expected_run_id())
        with tempfile.TemporaryDirectory() as temporary:
            errors = validation_errors(
                (plan,),
                self._discovery(),
                manifest,
                artifact_root=Path(temporary),
            )
        self.assertIn("selected contract set differs from run manifest", errors)

    def test_report_validation_rejects_contract_profile_mismatch(self) -> None:
        contract = ContractRequirement(
            contract_id="cpython.synthetic.profile.v1",
            source_contract="trusted:synthetic_helper",
            semantic_boundary="synthetic-boundary",
            provenance="Python/bytecodes.c:1; reviewed synthetic model",
            exclusions=PROFILE_EXCLUSIONS[:-1],
        )
        plan = replace(
            self._plan(),
            trust_status=TrustStatus.CONTRACTS_USED,
            contracts=(contract,),
            profile_exclusions=PROFILE_EXCLUSIONS,
        )
        with tempfile.TemporaryDirectory() as temporary:
            errors = validation_errors(
                (plan,),
                self._discovery(),
                self._manifest(plan),
                artifact_root=Path(temporary),
            )
        self.assertTrue(
            any(
                "contract-lint[profile-exclusion-mismatch]" in error
                for error in errors
            )
        )

    def test_kernel_checked_failure_region_is_a_distinct_valid_result(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "CallKwBoundMethodFailureExtracted.v"
            witness = root / "failure.vo"
            generated.write_text(self._failure_source())
            witness.write_bytes(b"kernel checked negative witness")
            plan = replace(
                self._validated_refutation_plan(),
                kernel_artifact="failure.vo",
            )
            plan = self._bind_kernel_dependency(plan, root)
            plan = mark_kernel_failure_region(
                plan,
                kernel_artifact_sha256=sha256_file(witness),
                kernel_checker="The Rocq Prover, version test",
                negative_witness="failure.vo",
                negative_witness_sha256=sha256_file(witness),
                negative_witness_theorem=plan.failure_adapter_theorem or "",
            )
            self.assertIs(
                plan.runtime_reproduction_status,
                RuntimeReproductionStatus.NOT_ASSESSED,
            )
            self.assertIsNone(plan.runtime_reproduction_artifact)
            self.assertIsNotNone(plan.failure_model_boundary)
            assert plan.failure_model_boundary is not None
            self.assertEqual(plan.failure_model_boundary.model_id, FAILURE_MODEL_ID)
            self.assertEqual(
                plan.failure_model_boundary.profile_exclusions,
                plan.profile_exclusions,
            )
            self.assertEqual(
                validation_errors(
                    (plan,),
                    self._discovery(),
                    self._manifest(plan, kernel_check_requested=True),
                    artifact_root=root,
                ),
                (),
            )

            missing_runtime = replace(plan, runtime_reproduction_status=None)
            errors = validation_errors(
                (missing_runtime,),
                self._discovery(),
                self._manifest(missing_runtime, kernel_check_requested=True),
                artifact_root=root,
            )
            self.assertTrue(
                any("runtime reproduction status" in error for error in errors)
            )

            wrong_boundary = replace(
                plan,
                failure_model_boundary=replace(
                    plan.failure_model_boundary, model_id="wrong-model"
                ),
            )
            errors = validation_errors(
                (wrong_boundary,),
                self._discovery(),
                self._manifest(wrong_boundary, kernel_check_requested=True),
                artifact_root=root,
            )
            self.assertTrue(
                any("model boundary id changed" in error for error in errors)
            )

    def test_failure_region_requires_a_refutation_claim_and_witness_theorem(self) -> None:
        plan = replace(
            self._plan(),
            proof_status=ProofStatus.FAILURE_REGION,
            trust_status=TrustStatus.SOURCE_DERIVED,
        )
        with tempfile.TemporaryDirectory() as temporary:
            errors = validation_errors(
                (plan,),
                self._discovery(),
                self._manifest(plan, kernel_check_requested=True),
                artifact_root=Path(temporary),
            )
        self.assertTrue(any("refutation claim" in error for error in errors))
        self.assertTrue(any("witness theorem" in error for error in errors))

    def test_failure_region_rejects_a_mutated_witness_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "CallKwBoundMethodFailureExtracted.v"
            kernel = root / "kernel.vo"
            witness = root / "witness.vo"
            generated.write_text(self._failure_source())
            kernel.write_bytes(b"kernel artifact")
            witness.write_bytes(b"negative witness")
            plan = self._validated_refutation_plan()
            plan = self._bind_kernel_dependency(plan, root)
            plan = mark_kernel_failure_region(
                plan,
                kernel_artifact_sha256=sha256_file(kernel),
                kernel_checker="The Rocq Prover, version test",
                negative_witness="witness.vo",
                negative_witness_sha256=sha256_file(witness),
                negative_witness_theorem=plan.failure_adapter_theorem or "",
            )
            manifest = self._manifest(plan, kernel_check_requested=True)
            self.assertEqual(
                validation_errors(
                    (plan,), self._discovery(), manifest, artifact_root=root
                ),
                (),
            )
            witness.write_bytes(b"mutated negative witness")
            errors = validation_errors(
                (plan,), self._discovery(), manifest, artifact_root=root
            )
            self.assertTrue(
                any("negative witness hash mismatch" in error for error in errors)
            )

    def test_failure_adapter_statement_and_evidence_mutations_fail_closed(
        self,
    ) -> None:
        base = self._validated_refutation_plan()
        source_mutations = (
            self._failure_source().replace('"3.test"', '"3.changed"', 1),
            self._failure_source().replace(
                "specialized_call_kw_bound_method",
                "generic_call_kw",
                1,
            ),
            self._failure_source().replace(
                "source_call_kw_bound_method_refinement_refuted",
                "different_source_theorem",
                1,
            ),
        )
        for source in source_mutations:
            with self.subTest(source=source):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    generated = root / "CallKwBoundMethodFailureExtracted.v"
                    generated.write_text(source)
                    plan = replace(
                        base,
                        generated_rocq_sha256=sha256_file(generated),
                    )
                    errors = validation_errors(
                        (plan,),
                        self._discovery(),
                        self._manifest(plan),
                        artifact_root=root,
                    )
                self.assertTrue(
                    any(
                        "failure-witness source binding is invalid" in error
                        for error in errors
                    )
                )

        binding = base.failure_witness_binding
        self.assertIsNotNone(binding)
        assert binding is not None
        changed_binding = replace(
            binding,
            guard_conditions=("py_recursion_remaining <= 1",),
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "CallKwBoundMethodFailureExtracted.v"
            generated.write_text(self._failure_source())
            changed = replace(
                base,
                failure_witness_binding=changed_binding,
                failure_evidence_bundle_sha256=(
                    failure_evidence_bundle_sha256(changed_binding)
                ),
            )
            errors = validation_errors(
                (changed,),
                self._discovery(),
                self._manifest(changed),
                artifact_root=root,
            )
        self.assertTrue(
            any(
                "failure-witness source binding is invalid" in error
                for error in errors
            )
        )

        changed = replace(base, failure_state_predicate="different predicate")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "CallKwBoundMethodFailureExtracted.v").write_text(
                self._failure_source()
            )
            errors = validation_errors(
                (changed,),
                self._discovery(),
                self._manifest(changed),
                artifact_root=root,
            )
        self.assertTrue(
            any("differs from ProofPlan" in error for error in errors)
        )

    def test_parameterized_failure_adapter_is_bound_to_artifact_identity(
        self,
    ) -> None:
        base = self._validated_refutation_plan()
        identity = base.artifact_identity
        self.assertIsNotNone(identity)
        assert identity is not None
        token = identity.removeprefix("artifact-v1-")
        canonical_module = "CallKwBoundMethodFailureExtracted"
        parameterized_module = f"{canonical_module}__artifact_{token}"
        canonical_construction = "CallKwBoundMethodConstructionExtracted"
        parameterized_construction = (
            f"{canonical_construction}__artifact_{token}"
        )
        source = (
            self._failure_source()
            .replace(canonical_module, parameterized_module)
            .replace(canonical_construction, parameterized_construction)
        )
        parameterized = replace(
            base,
            generated_rocq=f"generated/{parameterized_module}.v",
            generated_rocq_sha256=sha256_text(source),
            failure_binding_validation_status="not-run",
            failure_theorem_statement_sha256=None,
            failure_adapter_theorem=None,
        )
        validated = mark_failure_binding_validated(parameterized, source)
        self.assertEqual(
            validated.failure_adapter_theorem,
            f"{parameterized_module}.extracted_failure_region",
        )

        wrong_module = f"{canonical_module}__artifact_{'0' * len(token)}"
        wrong_source = (
            self._failure_source()
            .replace(canonical_module, wrong_module)
            .replace(
                canonical_construction,
                f"{canonical_construction}__artifact_{'0' * len(token)}",
            )
        )
        wrong = replace(
            parameterized,
            generated_rocq=f"generated/{wrong_module}.v",
        )
        with self.assertRaisesRegex(
            FailureWitnessValidationError,
            "differs from its artifact identity",
        ):
            mark_failure_binding_validated(wrong, wrong_source)

    def test_failure_adapter_validation_error_has_a_valid_open_shape(self) -> None:
        base = self._validated_refutation_plan()
        open_plan = replace(
            base,
            artifact_identity=None,
            generated_rocq=None,
            generated_rocq_sha256=None,
            kernel_artifact=None,
            failure_binding_validation_status="not-run",
            failure_theorem_statement_sha256=None,
            failure_adapter_theorem=None,
        )
        with tempfile.TemporaryDirectory() as temporary:
            errors = validation_errors(
                (open_plan,),
                self._discovery(),
                self._manifest(open_plan),
                artifact_root=Path(temporary),
            )
        self.assertEqual(errors, ())

    def test_positive_statement_and_evidence_mutations_fail_closed(self) -> None:
        base = self._validated_positive_plan()
        bridge_plan = synthesize_capability_bridge_plan(
            self._goal(ProofClaimKind.REFINEMENT)
        )
        source_mutations = (
            self._positive_source().replace('"3.test"', '"3.changed"', 1),
            self._positive_source().replace(
                "(extracted_generic input)",
                "(different_generic input)",
                1,
            ),
            self._positive_source().replace("d" * 64, "f" * 64, 1),
            self._positive_source().replace(
                "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
                "0" * 64,
                1,
            ),
            self._positive_source().replace(
                f'"{bridge_plan.semantic_sha256}"',
                f'"{"0" * 64}"',
                1,
            ),
            self._positive_source().replace(
                "  nil.\nDefinition proof_binding_required_fast_obligations",
                "  CPythonEffectBridges.GuardEntailsActionDomain :: nil.\n"
                "Definition proof_binding_required_fast_obligations",
                1,
            ),
            self._positive_source().replace(
                "CPythonEffectBridges.expose_selected_stage_obligations",
                "CPythonEffectBridges.assemble_stage_obligations",
                1,
            ),
        )
        for source in source_mutations:
            with self.subTest(source=source):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    generated = root / "generated.v"
                    generated.write_text(source)
                    changed = replace(
                        base,
                        generated_rocq_sha256=sha256_file(generated),
                    )
                    errors = validation_errors(
                        (changed,),
                        self._discovery(),
                        self._manifest(changed),
                        artifact_root=root,
                    )
                self.assertTrue(
                    any(
                        "positive proof source binding is invalid" in error
                        or "positive theorem statement hash mismatch" in error
                        for error in errors
                    )
                )

        binding = base.positive_proof_binding
        self.assertIsNotNone(binding)
        assert binding is not None
        unapproved_contract = ContractRequirement(
            contract_id="synthetic.changed.v1",
            source_contract="trusted:changed",
            semantic_boundary="changed-boundary",
            provenance="synthetic:test",
            exclusions=("allocation-failure",),
        )
        changed_binding = replace(binding, contracts=(unapproved_contract,))
        changed = replace(
            base,
            positive_proof_binding=changed_binding,
            positive_evidence_bundle_sha256=(
                positive_evidence_bundle_sha256(changed_binding)
            ),
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated.v").write_text(self._positive_source())
            errors = validation_errors(
                (changed,),
                self._discovery(),
                self._manifest(changed),
                artifact_root=root,
            )
        self.assertTrue(
            any("positive proof contracts differs from ProofPlan" in e for e in errors)
        )

        changed_counter_binding = replace(
            binding,
            state_counter_access_facts=(
                (
                    "_PUSH_FRAME",
                    "a" * 64,
                    "tstate->py_recursion_remaining",
                    "postfix-decrement",
                    -1,
                    "",
                    4661,
                    "b" * 64,
                ),
            ),
        )
        changed_counter = replace(
            base,
            positive_proof_binding=changed_counter_binding,
            positive_evidence_bundle_sha256=(
                positive_evidence_bundle_sha256(changed_counter_binding)
            ),
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated.v").write_text(self._positive_source())
            errors = validation_errors(
                (changed_counter,),
                self._discovery(),
                self._manifest(changed_counter),
                artifact_root=root,
            )
        self.assertTrue(
            any(
                "positive proof source binding is invalid" in error
                for error in errors
            )
        )

        changed = replace(base, source_evidence=("different:source",))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated.v").write_text(self._positive_source())
            errors = validation_errors(
                (changed,),
                self._discovery(),
                self._manifest(changed),
                artifact_root=root,
            )
        self.assertTrue(
            any("positive proof source evidence differs" in e for e in errors)
        )

    def test_kernel_state_transitions_do_not_cross_claim_kinds(self) -> None:
        base = replace(
            self._plan(),
            trust_status=TrustStatus.SOURCE_DERIVED,
            generated_rocq="generated.v",
            generated_rocq_sha256="1" * 64,
            kernel_artifact="proof.vo",
        )
        with self.assertRaisesRegex(ValueError, "failure region"):
            mark_kernel_failure_region(
                base,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
                negative_witness="proof.vo",
                negative_witness_sha256="2" * 64,
                negative_witness_theorem="Failure.refuted",
            )
        with self.assertRaisesRegex(ValueError, "proved"):
            mark_kernel_proved(
                base,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
            )
        refutation = self._validated_refutation_plan()
        with self.assertRaisesRegex(ValueError, "proved"):
            mark_kernel_proved(
                refutation,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
            )
        result = mark_kernel_failure_region(
            self._synthetic_bound(refutation),
            kernel_artifact_sha256="2" * 64,
            kernel_checker="rocq test",
            negative_witness="proof.vo",
            negative_witness_sha256="2" * 64,
            negative_witness_theorem=refutation.failure_adapter_theorem or "",
        )
        self.assertIs(result.proof_status, ProofStatus.FAILURE_REGION)
        self.assertFalse(result.bug_classification)

    def test_kernel_success_transitions_require_fact_provenance(self) -> None:
        positive = self._synthetic_bound(self._validated_positive_plan())
        positive = replace(
            positive,
            fact_provenance=(),
            fact_provenance_sha256=None,
            fact_provenance_validation_status="not-run",
        )
        with self.assertRaisesRegex(ValueError, "incomplete proof plan"):
            mark_kernel_proved(
                positive,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
            )

        refutation = self._synthetic_bound(self._validated_refutation_plan())
        refutation = replace(
            refutation,
            fact_provenance=(),
            fact_provenance_sha256=None,
            fact_provenance_validation_status="not-run",
        )
        with self.assertRaisesRegex(ValueError, "failure region"):
            mark_kernel_failure_region(
                refutation,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
                negative_witness="proof.vo",
                negative_witness_sha256="2" * 64,
                negative_witness_theorem=(
                    refutation.failure_adapter_theorem or ""
                ),
            )

    def test_kernel_success_transitions_require_complete_fact_coverage(self) -> None:
        positive = self._synthetic_bound(self._validated_positive_plan())
        positive_facts = tuple(
            fact
            for fact in positive.fact_provenance
            if fact.fact_path != "rule.guards"
        )
        assert positive.positive_proof_binding is not None
        positive_binding = replace(
            positive.positive_proof_binding,
            fact_provenance=positive_facts,
            fact_provenance_sha256=fact_provenance_sha256(positive_facts),
        )
        positive = replace(
            positive,
            fact_provenance=positive_facts,
            fact_provenance_sha256=fact_provenance_sha256(positive_facts),
            positive_proof_binding=positive_binding,
            positive_evidence_bundle_sha256=(
                positive_evidence_bundle_sha256(positive_binding)
            ),
        )
        with self.assertRaisesRegex(ValueError, "coverage path mismatch"):
            mark_kernel_proved(
                positive,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
            )

        refutation = self._synthetic_bound(self._validated_refutation_plan())
        failure_facts = tuple(
            fact
            for fact in refutation.fact_provenance
            if fact.fact_path != "rule.runtime_effects"
        )
        assert refutation.failure_witness_binding is not None
        failure_binding = replace(
            refutation.failure_witness_binding,
            fact_provenance=failure_facts,
            fact_provenance_sha256=fact_provenance_sha256(failure_facts),
        )
        refutation = replace(
            refutation,
            fact_provenance=failure_facts,
            fact_provenance_sha256=fact_provenance_sha256(failure_facts),
            failure_witness_binding=failure_binding,
            failure_evidence_bundle_sha256=(
                failure_evidence_bundle_sha256(failure_binding)
            ),
        )
        with self.assertRaisesRegex(ValueError, "coverage path mismatch"):
            mark_kernel_failure_region(
                refutation,
                kernel_artifact_sha256="2" * 64,
                kernel_checker="rocq test",
                negative_witness="proof.vo",
                negative_witness_sha256="2" * 64,
                negative_witness_theorem=(
                    refutation.failure_adapter_theorem or ""
                ),
            )

    def test_generated_provenance_hash_mutations_fail_closed(self) -> None:
        cases = (
            (
                self._validated_positive_plan(),
                "generated.v",
                self._positive_source(),
                "positive proof source binding is invalid",
            ),
            (
                self._validated_refutation_plan(),
                "CallKwBoundMethodFailureExtracted.v",
                self._failure_source(),
                "failure-witness source binding is invalid",
            ),
        )
        for base, relative, source, expected in cases:
            with self.subTest(relative=relative):
                mutated = source.replace(
                    base.fact_provenance_sha256 or "",
                    "0" * 64,
                    1,
                )
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    generated = root / relative
                    generated.write_text(mutated)
                    plan = replace(
                        base,
                        generated_rocq_sha256=sha256_file(generated),
                    )
                    errors = validation_errors(
                        (plan,),
                        self._discovery(),
                        self._manifest(plan),
                        artifact_root=root,
                    )
                self.assertTrue(any(expected in error for error in errors))


if __name__ == "__main__":
    unittest.main()
