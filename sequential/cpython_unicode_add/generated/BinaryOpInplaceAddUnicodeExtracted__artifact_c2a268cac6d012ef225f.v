(** The specialization installation path was checked against Python/specialize.c:2365 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_INPLACE_ADD_UNICODE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_c2a268cac6d012ef225f.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_c2a268cac6d012ef225f.


  Definition proof_binding_source_rule_sha256 : string :=
    "3b93fcaac09e430fb0356a25619fb4835dad4e4adaa2c0bda458f9acd2a0013b".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_INPLACE_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "03ea3aae1e3f8d9ed4d33d95c95ef6a3bae47859b31f2dca8147a5b683de974e".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "b81adcee9981d85e52a067c86ccf8181250037502dfe4c9b78cf5f9848c00cf4".
  Definition proof_binding_guard_facts_sha256 : string :=
    "769894543c4df06fc9b6d910b3c8ed54d642a349aa4c2d601d02129dfd185a0b".
  Definition proof_binding_macro_parts_sha256 : string :=
    "426341ccf79e272c3afe21d3c263335263e10e9d9bd2fdcb8553f469beeb4235".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "908f8342852e26ae6dbfa8a075842dd9baaaa3f068b42d29d1a5f1a5af553182".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "049f20563836dc7e0a8e26c0ae7c9a5eea641ef8d5c8379550667a5899afe5a9".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1070.
  Definition opcode_name : string := "BINARY_OP_INPLACE_ADD_UNICODE".
  Definition opcode_number : nat := 3.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_UNICODE"; "_GUARD_NOS_UNICODE"; "unused/5"; "_BINARY_OP_INPLACE_ADD_UNICODE"].
  Definition guard_conditions : list string :=
    ["! PyUnicode_CheckExact ( value_o )"; "! PyUnicode_CheckExact ( o )"; "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o"].
  Definition runtime_effects : list string :=
    ["_BINARY_OP_INPLACE_ADD_UNICODE:ERROR_IF:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_BINARY_OP_INPLACE_ADD_UNICODE".

  Definition extracted_kind : UnicodeAddKind := UnicodeAddInplace.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    runtime_guard extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_unicode_add extracted_kind (extracted_state input).
  (** The generic number/sequence slot path,
      Unicode action, and installer route are SourceEffect-bound. *)
  Definition generic_path_semantic_sha256 : string :=
    "ea41d04ab212feefbfe77d020456c431630b24309c830767fec992a1613bda54".
  Definition generic_path_binding_sha256 : string :=
    "6c1d803261a119867be9ab0853b52e9ac10b00be36140b8862863e7a150688d7".
  Definition generic_path_source_content_sha256 : string :=
    "748ebfc44a87a6a0d54d534914b544d522e270c3049a280556a66984b6e4f317".

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_binary_add extracted_kind (extracted_state input).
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
    intros input Hguard. apply unicode_add_guard_sufficient.
    - exact (installed_precondition extracted_kind input).
    - exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    intros input Hguard. unfold extracted_generic. rewrite Hguard. reflexivity.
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
    dispatch_unicode_add extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    unfold extracted_dispatch, dispatch_unicode_add, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (runtime_guard extracted_kind (extracted_state input));
      reflexivity.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      CPythonSpecialization.dispatch extracted_semantics input =
        generic_binary_add extracted_kind (extracted_state input).
  Proof.
    intros input.
    change ((if extracted_guard input
      then extracted_specialized input
      else extracted_generic (extracted_deopt input)) =
      generic_binary_add extracted_kind (extracted_state input)).
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply unicode_add_refinement.
      + exact (installed_precondition extracted_kind input).
      + exact Hguard.
    - unfold extracted_deopt, extracted_generic.
      rewrite Hguard. reflexivity.
  Qed.
End BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.

Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.extracted_guard_sufficient.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.extracted_refinement.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.extracted_deopt_preservation.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_c2a268cac6d012ef225f.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: b2d2666869283a0cc2287470c5961d3ba29a229f57e80a377854ee427d7840d3 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "b2d2666869283a0cc2287470c5961d3ba29a229f57e80a377854ee427d7840d3".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["cb06c626a2cba4da08aff1de4ada595ede41012abdf2d2e490b932c8f3c36934"; "9008fd6525fb0f3655286e363610f9502490d2d359a2198d3242cf6e92b3aabf"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,contract-establishes-action-domain,guard-entails-action-domain,guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=cb06c626a2cba4da08aff1de4ada595ede41012abdf2d2e490b932c8f3c36934 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=9008fd6525fb0f3655286e363610f9502490d2d359a2198d3242cf6e92b3aabf *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 9197d3f00aecc8fde5d497720d1f7bfda4e76a6e28a15cc3f0a84576801227b7 *)
(** adapter-effect-ir-sha256: aa39946c792e1bad7f37c5df786f82d211010d2cb8998c434aedab9f7a4ee2c1 *)
(** semantic-binding-ir-sha256: bcdb8c2a82a8c86324a6c80abbdd598e3348736c351b50dafe3e84a5e6402aec *)
(** typed-layout-ir-sha256: ac52e19eee44895cf3230f0b0c467a55d756a854df908631cf0c6960496f4307 *)
(** semantic-contract-id: structural-blueprint.30b28ed7fb44bfb9fe36.v1 *)
(** semantic-contract-sha256: 30b28ed7fb44bfb9fe36341593d22a375f900c473967a4dcf0ca80269c075a9e *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 97673c1f0f763c353332e0363324f3471e4d212664380debf621894dc23e2d82 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
