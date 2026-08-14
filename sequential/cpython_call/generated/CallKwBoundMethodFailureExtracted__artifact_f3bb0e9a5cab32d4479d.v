(** The specialization installation path was checked against Python/specialize.c:1824 (specialize_py_call_kw). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.16.0a0 (cd98657f0a8767e44c1db40dadedb5e278f7bdac).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted__artifact_f3bb0e9a5cab32d4479d.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodFailureExtracted__artifact_f3bb0e9a5cab32d4479d.
  Import CPythonCallKw CallKwBoundMethodConstructionExtracted__artifact_f3bb0e9a5cab32d4479d.


  Definition proof_binding_source_rule_sha256 : string :=
    "765e0d5e8460c63d41e7a6fd003911103e158afff96a5bb5aa485fb5be6ce0ef".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_KW_BOUND_METHOD".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "56f979f4c0afdf2c14b5b50e9fb3c548f33bca58be6ccd52bbfe2aebdf98a5e7".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "92e47661d74f88b437779fdb78ebe8c9d85689df4e043701f3514a7b6c0f04e9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "3fa8419967d4eedc023ce4edffdc7aff22f02038c28aedc9fab6600caadf07dd".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "8f009c97c5544688c2df6d20b43cdc78c621287b7514a2efbba3159a6fe56653".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "eb86c2fb6b8088a4709a181fb047cecb2fafbb85f5df70f5db29da1ec09f3cea".

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "cd98657f0a8767e44c1db40dadedb5e278f7bdac".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5538.
  Definition opcode_name : string := "CALL_KW_BOUND_METHOD".
  Definition opcode_number : nat := 154.
  Definition family_name : string := "CALL_KW".
  Definition deopt_target : string := "CALL_KW".
  Definition macro_parts : list string :=
    ["_RECORD_CALLABLE_KW"; "unused/1"; "_CHECK_PEP_523"; "_CHECK_METHOD_VERSION_KW"; "_EXPAND_METHOD_KW"; "flush"; "_PY_FRAME_KW"; "_SAVE_RETURN_OFFSET"; "_PUSH_FRAME"].
  Definition guard_conditions : list string :=
    ["IS_PEP523_HOOKED ( tstate )"; "Py_TYPE ( callable_o ) != & PyMethod_Type"; "! PyFunction_Check ( func )"; "( ( PyFunctionObject * ) func ) -> func_version != func_version"; "! PyStackRef_IsNull ( null )"].
  Definition witness_state_predicate : string :=
    "exact bound method with a Python function, PEP 523 disabled, well-formed keyword-call stack, and py_recursion_remaining = 0".
  Definition generic_observation : string :=
    "RecursionError at generic inline-frame entry".
  Definition specialized_observation : string :=
    "frame entry through unchecked _PUSH_FRAME".
  Definition bug_classification : bool := false.

  Theorem extracted_failure_region :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\
    ~ contextual_refinement
        (specialized_call_kw_bound_method bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof. exact source_call_kw_bound_method_refinement_refuted. Qed.
End CallKwBoundMethodFailureExtracted__artifact_f3bb0e9a5cab32d4479d.

Print Assumptions CallKwBoundMethodFailureExtracted__artifact_f3bb0e9a5cab32d4479d.extracted_failure_region.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized CALL/cache extraction adapter. *)
(** automatic-adapter-schema: effect-ir.call-cache.v1 *)
(** automatic-adapter-sha256: 059d98b022726da27c7ba9a95e8552c4a9bb7f7b084bf32d1f051c18e6fd8658 *)
(** adapter-effect-ir-sha256: 73ccbb954c0e53c39e0139ce650e835a349454b31a9dd9fac4a6e96b9dd35271 *)
(** semantic-contract-id: structural.call.ef2d2fdd01c66d6d52ae.v1 *)
(** semantic-contract-sha256: ef2d2fdd01c66d6d52ae4c850dc612a8d86e4d21e3e786b4ef2f926b88e7f414 *)
(** proof-schema: proof-schema.observation-refutation.v1 *)
(** proof-goal-sha256: eb5c6574d5417c57a8656dd3ecb9c57ea642ea201a0eb3bfeaca7d22e2aac461 *)
Definition extracted_goal_directed_composition :=
  GoalDirectedRefutation.observation_difference.
