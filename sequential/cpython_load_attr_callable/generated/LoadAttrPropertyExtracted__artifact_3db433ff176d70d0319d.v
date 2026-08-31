(** The specialization installation path was checked against Python/specialize.c:861 (do_specialize_instance_load_attr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from the installed callable LOAD_ATTR source
    branch, not a handwritten whole generic opcode. Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrPropertyConstructionExtracted__artifact_3db433ff176d70d0319d.
From CRIS.cpython_common Require Import Specialization.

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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.CounterTransitionSafety :: CPythonEffectBridges.FrameEntrySafety :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrPropertyExtracted__artifact_3db433ff176d70d0319d.
  Import CPythonLoadAttrCallable LoadAttrPropertyConstructionExtracted__artifact_3db433ff176d70d0319d.


  Definition proof_binding_source_rule_sha256 : string :=
    "37b81b37e68dacdf6f60e86e0c82edab0f24647d1648cf4f5b5b3f506af48e8c".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:LOAD_ATTR_PROPERTY".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "5b4ae0050902718cfec4d6999007cc5279bf447c2e4dcabed92d3e24f9883a63".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "022eed3066c489b780577d00a20f5e3d814fb36dae52ba3eeda04c2cce765170".
  Definition proof_binding_macro_parts_sha256 : string :=
    "90a0d6348c0f96202f9eed16010b4129cbaf7db565b8b32676cc9546b7f8ee72".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "48dff7e2eb5148a8302d5ad53510e8c35fd1b943ec1ba3d3b5387013c9fc7ab9".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "138e5032d1226b32becbcc27f97f91564ecb976c1171c1e2ccd6c2ed3022002a".

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3076.
  Definition opcode_name : string := "LOAD_ATTR_PROPERTY".
  Definition opcode_number : nat := 193.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition guard_uops : list string :=
    ["_GUARD_TYPE_VERSION"; "_CHECK_PEP_523"; "_LOAD_ATTR_PROPERTY_FRAME"; "_LOAD_ATTR_PROPERTY_FRAME"].
  Definition guard_conditions : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "IS_PEP523_HOOKED ( tstate )"; "f -> func_version != func_version"; "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize )"].
  Definition required_contract : string :=
    "trusted:macro:LOAD_ATTR_PROPERTY".
  Definition extracted_kind : call_kind := KProperty.
  (** Only the generic branch reachable under the installed
      context is source-extracted; no whole-opcode generic model is assumed. *)
  Definition generic_path_semantic_sha256 : string :=
    "052a06a95593cd3be6038fca4277acec9d026a9c8bc79d23ad2c3a673f56f978".
  Definition generic_path_binding_sha256 : string :=
    "ae174010bb976281df5aa680d3afb49444b9d467dc54e3689a9bbf9b9e3ef57f".
  Definition generic_path_source_content_sha256 : string :=
    "5b2e6259e74643eb0539ab6c5895f832a45cedb76bccd7afd0af268b9801d8b7".

  Definition Input : Type := InstalledInput KProperty.
  Definition extracted_state (input : Input) : State := installed_state input.
  Definition extracted_cache (input : Input) : Cache := installed_cache input.
  Definition extracted_guard (input : Input) : bool := guard_callable (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : Input) : Outcome :=
    specialized_callable KProperty (extracted_cache input) (extracted_state input).
  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).
  Definition extracted_deopt (input : Input) : Input := input.

  Theorem extracted_guard_sufficient :
    forall input, extracted_guard input = true -> fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof. intros input; apply callable_guard_sufficient. Qed.

  Theorem extracted_property_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard. unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input)) (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition := fun input => fast_path_precondition (extracted_cache input) (extracted_state input);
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
    - exact extracted_property_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics input)
        (extracted_generic input).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Definition extracted_input_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.
  Definition extracted_input_generic := extracted_generic.

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End LoadAttrPropertyExtracted__artifact_3db433ff176d70d0319d.

Print Assumptions LoadAttrPropertyExtracted__artifact_3db433ff176d70d0319d.extracted_property_refinement.
Print Assumptions LoadAttrPropertyExtracted__artifact_3db433ff176d70d0319d.extracted_conditional_contextual_refinement.
Print Assumptions LoadAttrPropertyExtracted__artifact_3db433ff176d70d0319d.extracted_dispatch_matches_generic.
Print Assumptions LoadAttrPropertyExtracted__artifact_3db433ff176d70d0319d.extracted_input_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 96f7e21edb8aef9e890ec4aa25ac6d4bceb8bfd1f11112a92b12b430d2d6129a *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "96f7e21edb8aef9e890ec4aa25ac6d4bceb8bfd1f11112a92b12b430d2d6129a".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "8a6055792bdee5b6f9600b2f604355f49f05635a5219cb06dba00ffefe1c1675"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,counter-transition-safety,frame-entry-safety,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=8a6055792bdee5b6f9600b2f604355f49f05635a5219cb06dba00ffefe1c1675 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 48551bedbb866aefd5fd270bce3377b4f279088b31c6fee5cc0110fe8d779eda *)
(** adapter-effect-ir-sha256: 92f3e7032a3df2386dd0c2e609ce1bee3ed5f3ea181b685429ead362b7bf79f2 *)
(** semantic-binding-ir-sha256: 68f007896438e3cc9868eedce55c5993b7de105910e8415e46bb0ac4b2c9896d *)
(** typed-layout-ir-sha256: 243e1b741f37e9374566aeb6ed92ebaccd353ee96b2f39b42c009238e44e51ce *)
(** semantic-contract-id: structural-blueprint.127fbdea826622f89dfa.v1 *)
(** semantic-contract-sha256: 127fbdea826622f89dfa5d7ac4839126c0ae74ecae7ac3e7eb6fe86bae62b727 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: a976ec872dbc2106496fedddafd28bc57fad5fc27dc4f1c4cb1240419b536c0b *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
