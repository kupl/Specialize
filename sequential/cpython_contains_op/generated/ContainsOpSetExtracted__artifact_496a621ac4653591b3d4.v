(** The specialization installation path was checked against Python/specialize.c:2927 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from a typed semantic CONTAINS_OP component in
    CPython 3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).
    Concrete opcode/uop spellings are diagnostic provenance only. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_496a621ac4653591b3d4.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_496a621ac4653591b3d4.


  Definition proof_binding_source_rule_sha256 : string :=
    "aed3419cb2a0fb6f6dc6bfa0b0b0e8e494f0a0253f33f9660548100667aa34c1".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CONTAINS_OP_SET".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "5c7ca63628c90f591aba073b5ef968ab15f26758a0b740f325a393f05e11cd25".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "560acb6f837741da9c4e59a083b41f13da65fe7252d41da8916e3d8f1304a208".
  Definition proof_binding_guard_facts_sha256 : string :=
    "c1977c2c893454c90cfb65ecefe3d850201afee526c6285d806fa80246375717".
  Definition proof_binding_macro_parts_sha256 : string :=
    "1bc9e5392aa590271facc4f59ed8f795d0d3eba57be623f84db0ec4ef88820b3".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-set-family.v1"; "cpython.predicate.exact-set-family.v1"; "cpython.predicate.exact-frozenset.v1"; "cpython.predicate.exact-set.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["516cf4550fa577f7314442255854b1bb1eaf4b5fcebfeb184b8116605cf24bd9"; "516cf4550fa577f7314442255854b1bb1eaf4b5fcebfeb184b8116605cf24bd9"; "55b602e22eef61491f0eef4bd124f85ad5a1977af0e87d9125159cca74f6fc65"; "5dba38481b5f62e95dde0669dd19e540edeee4bad7d59b6456d49ea0e596ffb8"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "8ea0511afb0251cea70d241011c5075dff239c94a9ec8614e8b447f987a3bf69".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "e5fec738ed6aee84d8665b76d5ae7d9c477e8efb50ef407db5969c6414524aea".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3384.
  Definition opcode_name : string := "CONTAINS_OP_SET".
  Definition opcode_number : nat := 173.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_ANY_SET"; "unused/1"; "_CONTAINS_OP_SET"; "_POP_TOP"; "_POP_TOP"].
  Definition guard_conditions : list string :=
    ["! PyAnySet_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_CONTAINS_OP_SET:ERROR_NO_POP:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_CONTAINS_OP_SET".

  Definition extracted_kind : ContainsKind := ContainsSet.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_contains extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_contains extracted_kind (extracted_state input).
  (** Generic membership dispatch, protocol
      slot resolution, installation, and the selected action are independently
      covered by this SourceEffectIR certificate. *)
  Definition generic_path_semantic_sha256 : string :=
    "5f6ad829b3066258e284d2e0ea1afe2d38f8d20a43bb822d893d2104255f3af1".
  Definition generic_path_binding_sha256 : string :=
    "d10c6779d41cc15b7c75b0c77173090793e8e3409a8d64150d55a8a7628fa776".
  Definition generic_path_source_content_sha256 : string :=
    "3a86e9358618f7a6e0fed18166614e3edb127cbc710989305fe9cb7318798bd1".

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_contains (extracted_state input).

  Theorem extracted_generic_matches_generic :
    forall input,
      extracted_generic input = generic_contains (extracted_state input).
  Proof.
    intros input.
    unfold extracted_generic.
    destruct (extracted_guard input) eqn:Hguard.
    - apply source_generic_step_sound. exact Hguard.
    - reflexivity.
  Qed.
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply contains_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply (CPythonEffectBridges.assemble_selected_stage_obligations
      proof_binding_required_guard_obligations
      proof_binding_required_fast_obligations
      proof_binding_required_deopt_obligations).
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_contains extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    unfold extracted_dispatch, dispatch_contains, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_contains extracted_kind (extracted_state input));
      reflexivity.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input = generic_contains (extracted_state input).
  Proof.
    intros input.
    transitivity (extracted_generic input).
    - change (contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input)).
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations input).
    - apply extracted_generic_matches_generic.
  Qed.
End ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.

Print Assumptions ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.extracted_guard_sufficient.
Print Assumptions ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.extracted_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.extracted_deopt_preservation.
Print Assumptions
  ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_496a621ac4653591b3d4.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 5b848ba58079dff0f53274b0441db846ef715f86e9c23e3d2e6cc4086604dbbc *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "5b848ba58079dff0f53274b0441db846ef715f86e9c23e3d2e6cc4086604dbbc".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["4b257e6da4eeb8c5c447703774aea405442bcbd7aaf29a45f72388d2ead25b39"; "f7ce7092d51b0eb699e26529b04009f917b15148d8049305d3b0ce266c05d144"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=4b257e6da4eeb8c5c447703774aea405442bcbd7aaf29a45f72388d2ead25b39 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=f7ce7092d51b0eb699e26529b04009f917b15148d8049305d3b0ce266c05d144 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 14870a6dfac17a9563f56b065e95c959766205355f0906b5f42b69b648606acc *)
(** adapter-effect-ir-sha256: aaaf45c3ed96887fedc26f6ad3b10fb0f7903e4d0aba8713a203bb63481130a2 *)
(** semantic-binding-ir-sha256: 8f9646f92fa5a209bad6961d3e88f4f27e84170daab67882c90ca667a71c292a *)
(** typed-layout-ir-sha256: 92cdc680f5265b9b5ad8aaa3166c0338bb8ac7f3765890f8250d345d738f907a *)
(** semantic-contract-id: structural-blueprint.db10a86a4f11ea1007e3.v1 *)
(** semantic-contract-sha256: db10a86a4f11ea1007e379981fcdea3fe595217f725804c5152988b40885c0bb *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 116213a6a3bea429f3c8f8f375e675d87521bd7ad01e0dd4c078bddf76b103c6 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
