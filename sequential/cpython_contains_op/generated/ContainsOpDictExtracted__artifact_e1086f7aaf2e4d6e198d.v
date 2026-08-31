(** The specialization installation path was checked against Python/specialize.c:2923 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from a typed semantic CONTAINS_OP component in
    CPython 3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).
    Concrete opcode/uop spellings are diagnostic provenance only. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_e1086f7aaf2e4d6e198d.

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
Module ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_e1086f7aaf2e4d6e198d.


  Definition proof_binding_source_rule_sha256 : string :=
    "4c2bbe58bba0cf44b0dfa13e61f6622562d33c558fb06638a215216a3cf6f590".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CONTAINS_OP_DICT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "448db37c3c67271184fae5a5be68c79cd1db805e0dc53810f77fbb092e979604".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "cbdbd9e3e2957ba00e66c7a2ddb83360fd358abd715947f5d051b4f5ad097f6b".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dbdf7a39131ec71844d458652e621a2ca316cc71556fb57b2fae78ec3a7ebe5f".
  Definition proof_binding_macro_parts_sha256 : string :=
    "188359a05bd5050c8afd51c030a25956f3bc057ebebc7e2743deed30c8f5418b".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-dict-family.v1"; "cpython.predicate.exact-dict-family.v1"; "cpython.predicate.exact-dict-family.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["05bacaceb89f35337ea7b3bd0d09a3d9f1c9341640a41e4d360e7e9a44a68ac5"; "05bacaceb89f35337ea7b3bd0d09a3d9f1c9341640a41e4d360e7e9a44a68ac5"; "05bacaceb89f35337ea7b3bd0d09a3d9f1c9341640a41e4d360e7e9a44a68ac5"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "41f5f0e761c207c339dbdb2e953860543f37445dc3dc92baf6a3ee8e25309ab1".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "f8d59bd2212f7859e5053aaaa67859cd346647122c97940cf484638fefd87991".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3403.
  Definition opcode_name : string := "CONTAINS_OP_DICT".
  Definition opcode_number : nat := 172.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_ANY_DICT"; "unused/1"; "_CONTAINS_OP_DICT"; "_POP_TOP"; "_POP_TOP"].
  Definition guard_conditions : list string :=
    ["! PyAnyDict_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_CONTAINS_OP_DICT:ERROR_NO_POP:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_CONTAINS_OP_DICT".

  Definition extracted_kind : ContainsKind := ContainsDict.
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
    "40b9c25920c0ab205de4bdcf1111863fa670095bd97cc7a7104c8669de4595ad".
  Definition generic_path_binding_sha256 : string :=
    "ff8e92d9d50490825b91c515aa964c13d766c34e0dd5db59de6abc5f570b29d0".
  Definition generic_path_source_content_sha256 : string :=
    "70ee141f3116e4decdf264f86a8ac7af2b303346edff9c153ef1debcc19d4582".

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
End ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.

Print Assumptions ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.extracted_guard_sufficient.
Print Assumptions ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.extracted_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.extracted_deopt_preservation.
Print Assumptions
  ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_e1086f7aaf2e4d6e198d.extracted_dispatch_matches_generic.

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
(** automatic-adapter-sha256: bc2e527e7feeef9f94cd7041adfeb331386c7903c41bb6f96a35831476a089c6 *)
(** adapter-effect-ir-sha256: 1831770e6f280740fff10e3e864e67cbfff17551279d4cf7082854ed9e780681 *)
(** semantic-binding-ir-sha256: 58b0192dca8a08252ea4eb24b3fbd2ea1e471562226504d73602af3af12d9084 *)
(** typed-layout-ir-sha256: 92cdc680f5265b9b5ad8aaa3166c0338bb8ac7f3765890f8250d345d738f907a *)
(** semantic-contract-id: structural-blueprint.9f569c375b97799a46cb.v1 *)
(** semantic-contract-sha256: 9f569c375b97799a46cb8da744a218bcdefcf3bef522df03507434632ebfd1f6 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 116213a6a3bea429f3c8f8f375e675d87521bd7ad01e0dd4c078bddf76b103c6 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
