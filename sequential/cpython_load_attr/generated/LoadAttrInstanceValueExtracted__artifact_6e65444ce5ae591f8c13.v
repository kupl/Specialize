(** The specialization installation path was checked against Python/specialize.c:658 (specialize_dict_access_inline). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from a guard-directed CPython LOAD_ATTR source
    branch; the whole generic opcode is not modeled. Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrInstanceValueConstructionExtracted__artifact_6e65444ce5ae591f8c13.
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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.
  Import CPythonLoadAttr CPythonLoadAttrCache
    LoadAttrInstanceValueConstructionExtracted__artifact_6e65444ce5ae591f8c13.

  Definition Input : Type := InlineInstalledInput.

  Definition proof_binding_source_rule_sha256 : string :=
    "0855aad0a3781ed7fff0681f8290f1043d7d089b4429f1ff639bf3f2f97c3ab0".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_INSTANCE_VALUE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "aa568f5340eea6b427c5857da2b0d395b246a67d41d8aeb7f34b5f5ecf5dd862".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "f4827f32b0568c24d656f18c4135373df444ebad2ae7d61acd678155b1214ee5".
  Definition proof_binding_macro_parts_sha256 : string :=
    "266d3cb31a4fc52a4c0799fda811c2797070a8e1ee01548d0e47aee3526a434e".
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
    "42c69fac3a3d8114a41c97b57f76938542715c3546e33edbcabc50d77e890078".

  Definition source_version : string := "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2941.
  Definition opcode_name : string := "LOAD_ATTR_INSTANCE_VALUE".
  Definition opcode_number : nat := 186.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition guard_uops : list string :=
    ["_GUARD_TYPE_VERSION"; "_CHECK_MANAGED_OBJECT_HAS_VALUES"; "_LOAD_ATTR_INSTANCE_VALUE"].
  Definition guard_conditions : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "! FT_ATOMIC_LOAD_UINT8 ( _PyObject_InlineValues ( owner_o ) -> valid )"; "attr_o == NULL"].
  Definition excluded_exit_classes : list string :=
    ["free_threaded_retry"].
  Definition fast_uop : string := "_LOAD_ATTR_INSTANCE_VALUE".
  Definition required_contract : string :=
    "trusted:uop:_LOAD_ATTR_INSTANCE_VALUE".
  (** Only the generic branch reachable under the installed
      context is source-extracted; no whole-opcode generic model is assumed. *)
  Definition generic_path_semantic_sha256 : string :=
    "083dcce2d3f65d76a343c6e519df9098cd9f14ed7048255f5ba3506f8a9de2c7".
  Definition generic_path_binding_sha256 : string :=
    "51731606f35f50dfce2107fbbd7aa442d3e26fe20c0bb2bd0dfa4820a5606041".
  Definition generic_path_source_content_sha256 : string :=
    "e62f4e2ca8065fde36ab94bb3ec1c671150220a4932cbe71d3b0152c3eeafd86".

  Definition extracted_state (input : Input) : State :=
    inline_installed_state input.
  Definition extracted_cache (input : Input) : Cache :=
    inline_installed_cache input.

  Definition extracted_guard (input : Input) : bool :=
    match stack (extracted_state input) with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object)
          (expected_type_version (extracted_cache input)) &&
        owner_inline_values_valid object &&
        slot_present
          (owner_slot object (cached_offset (extracted_cache input)))
    | _ => false
    end.

  Definition extracted_specialized (input : Input) : Outcome :=
    if extracted_guard input then
      match stack (extracted_state input) with
      | VOwner object :: rest =>
          match trusted_load_instance_value (extracted_cache input) object with
          | Some result => finish (extracted_state input) rest result
          | None => raise_without_pop (extracted_state input) EInternalInvariant
          end
      | _ => raise_without_pop (extracted_state input) EInternalInvariant
      end
    else Deoptimized (deopt (extracted_state input)).

  Definition extracted_generic (input : Input) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_attr (extracted_state input).
  Definition extracted_deopt (input : Input) : Input := input.

  Lemma extracted_guard_matches_model :
    forall input,
      extracted_guard input =
      guard_load_attr (extracted_cache input) (extracted_state input).
  Proof. reflexivity. Qed.

  Lemma extracted_specialized_matches_model :
    forall input,
      extracted_specialized input =
      specialized_load_attr (extracted_cache input) (extracted_state input).
  Proof. reflexivity. Qed.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      fast_path_precondition (extracted_cache input) (extracted_state input).
  Proof.
    intros input Hguard. rewrite extracted_guard_matches_model in Hguard.
    apply load_attr_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_load_attr_refinement :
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
       CPythonSpecialization.fast_path_precondition := fun input =>
         fast_path_precondition (extracted_cache input) (extracted_state input);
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
    - exact extracted_load_attr_refinement.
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

  Definition extracted_dispatch (input : Input) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics input.
  Definition extracted_input_dispatch := extracted_dispatch.
  Definition extracted_input_generic := extracted_generic.

  Theorem extracted_state_dispatch_refinement :
    forall input,
      contextual_refinement (extracted_dispatch input) (extracted_generic input).
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_source_installed_conditional_refinement :
    forall input,
      contextual_refinement (extracted_dispatch input) (extracted_generic input).
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input, extracted_dispatch input = extracted_generic input.
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.

Print Assumptions
  LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.extracted_load_attr_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.extracted_state_dispatch_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.extracted_source_installed_conditional_refinement.
Print Assumptions
  LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.extracted_input_dispatch_matches_generic.
Print Assumptions
  LoadAttrInstanceValueExtracted__artifact_6e65444ce5ae591f8c13.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: a3dd40e75208d5d32d6a892187cc289db458026a69ac2458f1a1f1483b8ae5f4 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "a3dd40e75208d5d32d6a892187cc289db458026a69ac2458f1a1f1483b8ae5f4".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "c347ca448fc8447a661e5406588c9ec2c10831d27d880882f820e29d1b1784db"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=c347ca448fc8447a661e5406588c9ec2c10831d27d880882f820e29d1b1784db *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 8e28702861e39329c76bcb05769e88a670cd79ce2e47447a8d080f07c475f1ee *)
(** adapter-effect-ir-sha256: da92bb0fc695a4945558483271c699b12d5ce1add459ac12ade130e0f7a5fbf6 *)
(** semantic-binding-ir-sha256: af25262860e597184599b3b318c8504493ab5f4a7cc062f9e0c3afa996858689 *)
(** typed-layout-ir-sha256: 98ee39a3241aa2c0d1ad5f74a0b43396b695f1e33635a43a47efa658b8df046f *)
(** semantic-contract-id: structural-blueprint.28612a9b08602309a4ac.v1 *)
(** semantic-contract-sha256: 28612a9b08602309a4ac7ba696cf4989b058dcbdf4c047f1b980dbe736968a10 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: e9c9e7ee5b7858b6ba82464ccee162bbaf76937521283faff1282e3663d22be1 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
