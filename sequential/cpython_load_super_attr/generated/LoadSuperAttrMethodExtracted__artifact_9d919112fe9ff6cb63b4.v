(** The specialization installation path was checked against Python/specialize.c:484 (_Py_Specialize_LoadSuperAttr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_SUPER_ATTR_METHOD] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_9d919112fe9ff6cb63b4.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_9d919112fe9ff6cb63b4.


  Definition proof_binding_source_rule_sha256 : string :=
    "f3e33a11ff5d56e6cb0d9f53c529ac0e4982671291a79c184acf5952df41277e".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_SUPER_ATTR_METHOD".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "22a117e18de6690f9583fa98a83d490f3e057f7067b315c72c2da391d39d20df".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "12379b2a9ddd0365a65ddc9a95a7edbec5a70407185ca2c3270d05956e856410".
  Definition proof_binding_macro_parts_sha256 : string :=
    "0129e35163636f723749bf6d9ed504d5985c6d0bb0dcba14b9e9c5af65e60ef1".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "e5cba600cdeef6447aa4957ccdb20249dd10da90c032d6f1c3db086af49a0431".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2767.
  Definition opcode_name : string := "LOAD_SUPER_ATTR_METHOD".
  Definition opcode_number : nat := 199.
  Definition family_name : string := "LOAD_SUPER_ATTR".
  Definition deopt_target : string := "LOAD_SUPER_ATTR".
  Definition macro_parts : list string :=
    ["_RECORD_NOS"; "unused/1"; "_GUARD_LOAD_SUPER_ATTR_METHOD"; "_LOAD_SUPER_ATTR_METHOD"].
  Definition guard_uops : list string :=
    ["_GUARD_LOAD_SUPER_ATTR_METHOD"; "_GUARD_LOAD_SUPER_ATTR_METHOD"].
  Definition guard_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( class )"].
  Definition runtime_effects : list string :=
    ["_LOAD_SUPER_ATTR_METHOD:ERROR_NO_POP:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_LOAD_SUPER_ATTR_METHOD".

  Definition extracted_kind : SuperAttrKind := SuperAttrMethod.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_super_attr extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_super_attr extracted_kind (extracted_state input).
  (** Compiler context, generic lookup,
      installer selection, and the direct super action are bound by this
      SourceEffectIR path. *)
  Definition generic_path_semantic_sha256 : string :=
    "84f710410df8a761fb724a2a90f410e5023fc363ad2fc03af7e533f27245e2dc".
  Definition generic_path_binding_sha256 : string :=
    "f3a44e641a5277472cf72de3337f412d1baf4b71a33e27e396cade97cba29d2b".
  Definition generic_path_source_content_sha256 : string :=
    "eb6c609de708c55714c7fb90d6ca19ab4703ae7ad85a7130f800381e961cba11".

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_super_attr extracted_kind (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).
  Definition extracted_contextual_refinement : Outcome -> Outcome -> Prop :=
    contextual_refinement extracted_kind.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply super_attr_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      extracted_contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      extracted_contextual_refinement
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
       CPythonSpecialization.contextual_refinement :=
         extracted_contextual_refinement |}.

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
    dispatch extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      extracted_contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    intros input.
    unfold extracted_dispatch, CPythonLoadSuperAttr.dispatch,
      extracted_generic, extracted_guard, extracted_specialized.
    destruct (guard_super_attr extracted_kind (extracted_state input));
      reflexivity.
  Qed.

  Theorem extracted_dispatch_observation_matches_generic :
    forall input,
      observe_method (extracted_dispatch input) =
      observe_method (extracted_generic input).
  Proof.
    intros input.
    pose proof
      (extracted_conditional_contextual_refinement input) as Hrefinement.
    exact Hrefinement.
  Qed.
End LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.

Print Assumptions LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.extracted_refinement.
Print Assumptions LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrMethodExtracted__artifact_9d919112fe9ff6cb63b4.extracted_dispatch_observation_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 9a0e6080ad6c9131b3c4856e188e8bc7399bcfac1bf9b90d3ca8520dd4eb38c8 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "9a0e6080ad6c9131b3c4856e188e8bc7399bcfac1bf9b90d3ca8520dd4eb38c8".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "e488f067b7ba030415f83248aead3d5004be6eaa028a463551d72fb69e05d6e5"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=e488f067b7ba030415f83248aead3d5004be6eaa028a463551d72fb69e05d6e5 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: ab3edd647c8013644fe41b364b5cbe517b3a1e71e29816c0e3a8eca43c2776d5 *)
(** adapter-effect-ir-sha256: 5721217da8d56f0dee1f6906b408bf74bf740354c4f9cbc553d0213456f540d2 *)
(** semantic-binding-ir-sha256: d5bf8a825f52eb50aa69cbda9251cc90c22d9b2842f2bfea15dd9b2c65e8d16a *)
(** typed-layout-ir-sha256: 404b1bbe8c253ba5f42d713c342cd325028e9fa395d57d8f1d495dabc416c9f8 *)
(** semantic-contract-id: structural-blueprint.a38558c569fdd6cb2484.v1 *)
(** semantic-contract-sha256: a38558c569fdd6cb248480e02169e0dc53011100d4eef516594be975c7d3ab95 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 0b7c27847475dab1a0ba37251c7043b67606dad15a3a47b4a20881fd1b801ae1 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
