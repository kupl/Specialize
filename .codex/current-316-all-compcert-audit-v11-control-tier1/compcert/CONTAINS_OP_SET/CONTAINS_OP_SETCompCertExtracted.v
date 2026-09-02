(** The specialization installation path was checked against Python/specialize.c:2927 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CONTAINS_OP_SET] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  the selected C leaf is opaque and both routes select that same leaf;
    only the generated Tier-1 Boolean/negative-error/stack postlude is compared. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedOpaqueBinaryCallClightCertificate.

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
Module ContainsOpSetExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "ee58c8800e3ade621c6a860fd84c871113a3faeabae10f12713c8c8959556f39".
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
    "e358a6f74e84dfc7209036660e7ab4c691c64f1af09797bd1f7320f534bc230d".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3384.
  Definition opcode_name : string := "CONTAINS_OP_SET".
  Definition opcode_number : nat := 173.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition generic_path_semantic_sha256 : string :=
    "72df905c76036cb11021f43ad2fed5b4f19dfafe6686c30cd873892f2aad1758".
  Definition generic_path_binding_sha256 : string :=
    "77cd8f68d6abc47efca3e60fd21d972d9cfdeab581317c09b70f18d14f64a6d9".
  Definition compcert_evidence_id : string :=
    "745e62c8d23df507f50e1dbad3e2e8e58c546c1a8645e09b13aa0a580ab57f1d".
  Definition observation_model_id : string :=
    "cpython-guard-selected-opaque-binary-call-membership-result-error-stack.v1".

  Definition selected_opaque_c_leaf : string :=
    "_PySet_Contains".

  Definition source_normalization_profile : string :=
    "cpython.sequence-slot.same-opaque-membership-leaf-under-exact-container-guard.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-opaque-binary-call.membership-int+retained-action+two-pops.v1".
  Definition fast_macro_body_sha256 : string :=
    "5c7ca63628c90f591aba073b5ef968ab15f26758a0b740f325a393f05e11cd25".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "75e76f843f110bd066e42fc507d297e2ccf2f749650162a87db5de5e600ff9a4".
  Definition generated_postlude_semantic_sha256 : string :=
    "b53efc801859fadcf6df37dd09517a520c30fbcad5bd915ed88b6c332c64fceb".
  Definition generated_postlude_source_witness_sha256 : string :=
    "d0dea4de46e9feef0339cad677edd53bd881807dfd4d58f003f795e3ef452180".
  Definition generated_fast_target_sha256 : string :=
    "20a3f37bbc98119ab5355ed3e9c34cc71732c1bccd2ab99cd27f26e42776c5c9".
  Definition generated_fast_action_sha256 : string :=
    "29fd75169b11f8f58f663a6b47d764a3d93b23cb627f937646408b9232846282".
  Definition generated_fast_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".
  Definition generated_generic_target_sha256 : string :=
    "91d235b395359ed866567ef2dfb38fe60498fad53c72810635c235ebae5858ff".
  Definition generated_generic_action_sha256 : string :=
    "10816e5a32c1632f3b55b6ae75cc82b8c755298fa982970cde75a7af66a81a80".
  Definition generated_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_generic_globalenv_binding.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.

    Definition COutcome : Type := CObservation -> Prop.
    Definition extracted_generated_postlude_receipt :
        generated_binary_postlude_receipt :=
      {| gbpr_fast_cleanup := GeneratedPostActionConsumesTwo;
         gbpr_generic_cleanup := GeneratedPostActionConsumesTwo;
         gbpr_fast_error := GeneratedInterpreterErrorUnwind;
         gbpr_generic_error := GeneratedInterpreterErrorUnwind;
         gbpr_fast_cleanup_call_count := 2%nat;
         gbpr_generic_cleanup_call_count :=
           2%nat;
         gbpr_fast_result_store_offset :=
           (-2)%Z;
         gbpr_generic_result_store_offset :=
           (-2)%Z;
         gbpr_fast_success_stack_delta :=
           (-1)%Z;
         gbpr_generic_success_stack_delta :=
           (-1)%Z |}.

    Definition extracted_generated_postlude_valid : bool :=
      generated_retained_binary_postlude_valid
        extracted_generated_postlude_receipt.

    Theorem extracted_generated_postlude_valid_checked :
      extracted_generated_postlude_valid = true.
    Proof. vm_compute. reflexivity. Qed.


    Definition MacroObservation : Type :=
      retained_membership_macro_observation.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude :
        CObservation -> MacroObservation -> Prop :=
      generated_retained_membership_postlude
        extracted_generated_postlude_receipt observed_outcome.

    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation observation,
        extracted_observable_postlude action_observation observation ->
        match observation with
        | RetainedMembershipFalse
        | RetainedMembershipTrue =>
            retained_membership_observed_input_consumption observation =
              2%nat /\
            retained_membership_observed_output_count observation = 1%nat
        | RetainedMembershipError =>
            retained_membership_observed_input_consumption observation =
              0%nat /\
            retained_membership_observed_output_count observation = 0%nat
        end.
    Proof.
      intros action_observation observation Hpostlude.
      exact (generated_retained_membership_postlude_stack_shape
        extracted_generated_postlude_receipt CObservation observed_outcome
        action_observation observation Hpostlude).
    Qed.


    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Definition execute_body_at
        (body : statement)
        (initial_environment : env)
        (initial_temporary_environment : temp_env)
        (initial_memory : Memory.Mem.mem) : COutcome :=
      fun observation =>
        identical_action_execution Clight.function_entry2
          extracted_action_globalenv body initial_environment
          initial_temporary_environment initial_memory
          (observed_trace observation) (observed_temps observation)
          (observed_memory observation) (observed_outcome observation).

    Definition selected_macro (action : COutcome) : Outcome :=
      fun observation =>
        exists action_observation,
          action action_observation /\
          extracted_observable_postlude action_observation observation.

    Record State : Type := {
      runtime_guard : bool;

      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      (** Generic behavior outside the source-checked slot guard is not
          parsed and is intentionally opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      True.

    Definition execute_body (body : statement) (s : State) : COutcome :=
      execute_body_at body
        (initial_env s) (initial_temps s) (initial_memory s).

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro
        (execute_body
          (fn_body (ciap_fast_function extracted_checked_clight_pair)) s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro
        (execute_body
          (fn_body (ciap_generic_function extracted_checked_clight_pair)) s).

    Definition extracted_generic (s : State) : Outcome :=
      if runtime_guard s
      then extracted_selected_generic s
      else opaque_generic_outside_guard s.

    Definition extracted_deopt (s : State) : State := s.

    Theorem extracted_guard_sufficient :
      forall s,
        extracted_guard s = true ->
        extracted_fast_path_precondition s.
    Proof. intros s _. exact I. Qed.

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard.
      assert (Haction :
        forall action_observation,
          execute_body
            (fn_body (ciap_fast_function
              extracted_checked_clight_pair)) s action_observation <->
          execute_body
            (fn_body (ciap_generic_function
              extracted_checked_clight_pair)) s action_observation).
      {
        intro action_observation.
        unfold execute_body, execute_body_at.
        exact (GuardSelectedOpaqueBinaryCallClightCertificate.extracted_action_execution_agreement
          (initial_env s) (initial_temps s) (initial_memory s)
          (observed_trace action_observation)
          (observed_temps action_observation)
          (observed_memory action_observation)
          (observed_outcome action_observation)).
      }
      unfold contextual_refinement.
      intro observation.
      unfold extracted_guard in Hguard.
      unfold extracted_generic.
      rewrite Hguard.
      unfold extracted_specialized, extracted_selected_generic,
        selected_macro.
      split.
      - intros (action_observation & Hrun & Hpostlude).
        exists action_observation. split.
        + apply (proj1 (Haction action_observation)). exact Hrun.
        + exact Hpostlude.
      - intros (action_observation & Hrun & Hpostlude).
        exists action_observation. split.
        + apply (proj2 (Haction action_observation)). exact Hrun.
        + exact Hpostlude.
    Qed.

    Theorem extracted_deopt_preservation :
      forall s,
        extracted_guard s = false ->
        contextual_refinement
          (extracted_generic (extracted_deopt s))
          (extracted_generic s).
    Proof. intros s _. unfold extracted_deopt, contextual_refinement; tauto. Qed.

    Definition extracted_semantics : CPythonSpecialization.Semantics :=
      {| CPythonSpecialization.State := State;
         CPythonSpecialization.Outcome := Outcome;
         CPythonSpecialization.guard := extracted_guard;
         CPythonSpecialization.fast_path_precondition :=
           extracted_fast_path_precondition;
         CPythonSpecialization.specialized := extracted_specialized;
         CPythonSpecialization.generic := extracted_generic;
         CPythonSpecialization.deopt := extracted_deopt;
         CPythonSpecialization.contextual_refinement :=
           contextual_refinement |}.

    Definition extracted_base_proof_obligations :
        CPythonSpecialization.ProofObligations extracted_semantics.
    Proof.
      constructor.
      - exact extracted_guard_sufficient.
      - exact extracted_guarded_refinement.
      - exact extracted_deopt_preservation.
    Defined.

    Definition extracted_proof_obligations :
        CPythonSpecialization.ProofObligations extracted_semantics :=
      CPythonEffectBridges.expose_selected_stage_obligations
        proof_binding_required_guard_obligations
        proof_binding_required_fast_obligations
        proof_binding_required_deopt_obligations
        extracted_base_proof_obligations.

    Definition extracted_dispatch (s : State) : Outcome :=
      CPythonSpecialization.dispatch extracted_semantics s.

    Theorem extracted_conditional_contextual_refinement :
      forall s,
        contextual_refinement
          (extracted_dispatch s) (extracted_generic s).
    Proof.
      intros s.
      exact (CPythonSpecialization.conditional_contextual_refinement
        extracted_semantics extracted_proof_obligations s).
    Qed.
  End RelationalSpecialization.
End ContainsOpSetExtracted.

Print Assumptions
  ContainsOpSetExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 6374221f574fdd7ab9e5e3384b203b0b5d119cfb6a5c773f83a3484fd55d8e40 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "6374221f574fdd7ab9e5e3384b203b0b5d119cfb6a5c773f83a3484fd55d8e40".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["4b257e6da4eeb8c5c447703774aea405442bcbd7aaf29a45f72388d2ead25b39"; "209e38bfed95eb78e437fad28eba87a4cc10ac79043b63bd032e7560b34084e9"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "c0cca6199ab4e7b82ac09500dd242ae9f15e66e637d18f0ad85f24f76cdada79"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=4b257e6da4eeb8c5c447703774aea405442bcbd7aaf29a45f72388d2ead25b39 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=209e38bfed95eb78e437fad28eba87a4cc10ac79043b63bd032e7560b34084e9 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=c0cca6199ab4e7b82ac09500dd242ae9f15e66e637d18f0ad85f24f76cdada79 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 0c9a2f953b27b1060280bbd402f2ad77bef448ff7ac79093d02c16047496d906 *)
(** adapter-effect-ir-sha256: d0a03a58a8dafa416100efa637361dcbc33faae12a9db31cb4d8381b75b41bd9 *)
(** semantic-binding-ir-sha256: d9e26bd15de54ae90eb90c5c21703ed5b9609fcf56fd9586a449e6d3a0783737 *)
(** typed-layout-ir-sha256: 92cdc680f5265b9b5ad8aaa3166c0338bb8ac7f3765890f8250d345d738f907a *)
(** semantic-contract-id: structural-blueprint.877e2f5b26ea547e95d5.v1 *)
(** semantic-contract-sha256: 877e2f5b26ea547e95d5134c7019b7410172bbe467713a3f5c72170893ce78d1 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 4e8d47a4adb16a53c608da2275ccf050cd010fa6c631f46c351c928d33f0907d *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
