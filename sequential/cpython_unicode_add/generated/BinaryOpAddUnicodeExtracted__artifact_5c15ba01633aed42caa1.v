(** The specialization installation path was checked against Python/specialize.c:2390 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_ADD_UNICODE] in CPython
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_5c15ba01633aed42caa1.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_5c15ba01633aed42caa1.


  Definition proof_binding_source_rule_sha256 : string :=
    "f4b0c81867e755f7612b44f21ca5f57f8ff499f76103e8e2b667804723e96bdb".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "a1aa024ca2e4d4d0a154f8cc10c5616ecd4bc70f08e601cb20184474f7995822".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "04f39d437b50b78fab1269583017be1269c050fe5b97b7c9b518d976c1f86d3f".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dc40f7daca67d86580a76ff12937827d3bf2b30dac7305df6397e3f6b4165dcd".
  Definition proof_binding_macro_parts_sha256 : string :=
    "f4109a533562333b75544629df84242cb308ecc999e4c71b6cb632b8e9747a41".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "e7f0d72867129d96560a31cd2c7d57d8d581181bd655d8c66e12dbd3d385c2b0".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "d7bde6a8485732d2f014eec294cd91675a617b3e220ccbe5b94e44d8a99a8daf".

  Definition source_version : string :=
    "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 962.
  Definition opcode_name : string := "BINARY_OP_ADD_UNICODE".
  Definition opcode_number : nat := 131.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_UNICODE"; "_GUARD_NOS_UNICODE"; "unused/5"; "_BINARY_OP_ADD_UNICODE"; "_POP_TOP_UNICODE"; "_POP_TOP_UNICODE"].
  Definition guard_conditions : list string :=
    ["! PyUnicode_CheckExact ( value_o )"; "! PyUnicode_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_BINARY_OP_ADD_UNICODE:ERROR_NO_POP:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_BINARY_OP_ADD_UNICODE".

  Definition extracted_kind : UnicodeAddKind := UnicodeAddPlain.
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
    "6c07af93e63fe50385248603268744ad2cc88306b74b6854c85adee26b10f75e".
  Definition generic_path_binding_sha256 : string :=
    "7a1af35a148c51b2bc2f1e40da1d14430b177e8f4bef3f852eb1f129a0cb8d74".
  Definition generic_path_source_content_sha256 : string :=
    "084d6e3d7fc775abad0dfed3b39035e92ccc7e4114729e26f0a907ae6e6c534c".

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
End BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.

Print Assumptions BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.extracted_guard_sufficient.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.extracted_refinement.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.extracted_deopt_preservation.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_5c15ba01633aed42caa1.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: a449eeef1a9591a5a0be4b5ec02662d703d891a6eb834b4324c5bbf0a9445e5f *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "a449eeef1a9591a5a0be4b5ec02662d703d891a6eb834b4324c5bbf0a9445e5f".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718"; "d8c5df91227f02f83ebe9ee95c21959412442d696502ad84240afcb609347ba7"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=d8c5df91227f02f83ebe9ee95c21959412442d696502ad84240afcb609347ba7 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 253beef496c2be5c147bffee30799080bf3f3aef462a84349fd288585a5dc147 *)
(** adapter-effect-ir-sha256: 0707ebe18aa18d5285953b174458f342dfabd15c383e373968c419f1a0cdd6d9 *)
(** semantic-binding-ir-sha256: 76615a3d5ff8bf4b3424ea1ab07026a5dda7ab70c5fad73015f232ee88361095 *)
(** typed-layout-ir-sha256: f0d1adc93a9625c409a22a6a8e5bc25436a7c21e2c664ca44543aaf5c5fd84a4 *)
(** semantic-contract-id: structural-blueprint.25bf4fd772efa74328bc.v1 *)
(** semantic-contract-sha256: 25bf4fd772efa74328bcd9d53e0d88b4e432bdca8ca06f0541adcadfbfe51d7e *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: f3f4507fefe16db0a29878b177d11d499f8a7ef9e58a03f77b60f4a6c3351b96 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
