(** The specialization installation path was checked against Python/specialize.c:1215 (do_specialize_instance_load_attr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from CPython's callable LOAD_ATTR tier-1 protocol.
    The property route has no physical function-version cache entry; its live
    code flags, keyword-only arity, positional arity, and stack-space checks
    are represented separately by [property_code_flags_valid],
    [property_kwonly_zero], [property_frame_shape], and [frame_stack_space].
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrPropertyExtracted__artifact_e9384e63a375bc2f0d85.
  Import CPythonLoadAttrCallable LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.


  Definition proof_binding_source_rule_sha256 : string :=
    "31f5cd0db24df5f05428b219e8f883894d97a367ebef64805898ccc55680ee79".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:LOAD_ATTR_PROPERTY".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "fba12d93006b3198e3e5d8f83a76145832d40bf1ccdaa8a6e6168c91286dea14".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "00a5d1086b13ec6f744e053cb139cee41be4dc4c9bd7ae52c746f39c3055db49".
  Definition proof_binding_macro_parts_sha256 : string :=
    "60a3ef42922d4e15cae62c02fb4570198086db62565e7c66d8f48442c4fbdf85".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "45b2c71034d420be5516c8e82a398b49b32b5e37e72268fdd6950931d3f45189".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "a0830d8a617a976a241519a19b0e8cc46eabf8dd9a9e519174325621e267a34a".

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2509.
  Definition opcode_name : string := "LOAD_ATTR_PROPERTY".
  Definition opcode_number : nat := 187.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition source_execution_protocol : string :=
    "property-live-code-shape-tier1".
  Definition guard_uops : list string :=
    ["_CHECK_PEP_523"; "_GUARD_TYPE_VERSION"; "_LOAD_ATTR_PROPERTY_FRAME"; "_LOAD_ATTR_PROPERTY_FRAME"; "_LOAD_ATTR_PROPERTY_FRAME"; "_LOAD_ATTR_PROPERTY_FRAME"].
  Definition guard_conditions : list string :=
    ["tstate -> interp -> eval_frame"; "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "( code -> co_flags & ( CO_VARKEYWORDS | CO_VARARGS | CO_OPTIMIZED ) ) != CO_OPTIMIZED"; "code -> co_kwonlyargcount"; "code -> co_argcount != 1"; "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize )"].
  Definition cache_names : list string :=
    ["type_version"; "fget"].
  Definition cache_sizes : list nat :=
    [2; 4].
  Definition required_contract : string :=
    "trusted:macro:LOAD_ATTR_PROPERTY".
  Definition required_construction_contract : string :=
    "descriptor-analysis+type-version+live-property-code-shape".

  Definition Input : Type := LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.Input.
  Definition extracted_state (input : Input) : State :=
    LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.installed_state input.
  Definition extracted_cache (input : Input) : PropertyCodeShapeCache :=
    LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.installed_cache input.
  Definition extracted_guard (input : Input) : bool :=
    guard_property_code_shape (extracted_cache input) (extracted_state input).
  Definition extracted_specialized (input : Input) : Outcome :=
    specialized_property_code_shape
      (extracted_cache input) (extracted_state input).
  Definition extracted_generic (input : Input) : Outcome :=
    generic_load_attr (extracted_state input).
  Definition extracted_deopt (input : Input) : Input := input.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      property_code_shape_fast_path_precondition
        (extracted_cache input) (extracted_state input).
  Proof. intros input; apply property_code_shape_guard_sufficient. Qed.

  Theorem extracted_property_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard. apply property_code_shape_refinement.
    - apply LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.input_installed_cache_sound.
    - exact Hguard.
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
         property_code_shape_fast_path_precondition
           (extracted_cache input) (extracted_state input);
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    constructor.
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
  Definition extracted_input_generic (input : Input) : Outcome :=
    extracted_generic input.

  Theorem extracted_input_dispatch_matches_generic :
    forall input, extracted_input_dispatch input = extracted_input_generic input.
  Proof.
    apply extracted_conditional_contextual_refinement.
  Qed.
End LoadAttrPropertyExtracted__artifact_e9384e63a375bc2f0d85.

Print Assumptions LoadAttrPropertyExtracted__artifact_e9384e63a375bc2f0d85.extracted_guard_sufficient.
Print Assumptions LoadAttrPropertyExtracted__artifact_e9384e63a375bc2f0d85.extracted_property_refinement.
Print Assumptions LoadAttrPropertyExtracted__artifact_e9384e63a375bc2f0d85.extracted_conditional_contextual_refinement.
Print Assumptions LoadAttrPropertyExtracted__artifact_e9384e63a375bc2f0d85.extracted_input_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized CALL/cache extraction adapter. *)
(** automatic-adapter-schema: effect-ir.call-cache.v1 *)
(** automatic-adapter-sha256: c376140918dd969321889408cb93ee03f9f4989f1ab8472300a773d495b70352 *)
(** adapter-effect-ir-sha256: f7a4132ae621ea3f62605bf601d527f78d2ddfa80d0e8c6d8e2b168af46f1516 *)
(** semantic-contract-id: structural.cache.f8f20f171ae072850188.v1 *)
(** semantic-contract-sha256: f8f20f171ae072850188d52983fbc739a612e89f42c2158e14240046f37f08f8 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: fc25687ee80ef5a324020a11a34b8a054de676f00eae8a4c8293bd0f2de4b95f *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
