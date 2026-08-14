(** The specialization installation path was checked against Python/specialize.c:2132 (specialize_py_call_kw). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted__artifact_62225583eda2d68b6678.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodFailureExtracted__artifact_62225583eda2d68b6678.
  Import CPythonCallKw CallKwBoundMethodConstructionExtracted__artifact_62225583eda2d68b6678.


  Definition proof_binding_source_rule_sha256 : string :=
    "41725d9a173ec0f8dbbffd0052d7e4ed339cd1033cf928fb7d17456f5c916507".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_KW_BOUND_METHOD".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "9806f3da26beb6d05a519f92f7f7f1fdd07fab7f2245d750f755542d159c7cee".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d7b24ebcad8fa0e5d3bb9e8f7f5f5ebd7903f29875767fba7e9e6e830ff9ed8c".
  Definition proof_binding_macro_parts_sha256 : string :=
    "41de53b537a8202226e326b38b446afab2c4033291711c9286f039f2785f844a".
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
    "c92973c7639fe8882d8657d976ba9d7967038dc00c28b2cc55c34bd0c88c1f72".

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4760.
  Definition opcode_name : string := "CALL_KW_BOUND_METHOD".
  Definition opcode_number : nat := 151.
  Definition family_name : string := "CALL_KW".
  Definition deopt_target : string := "CALL_KW".
  Definition macro_parts : list string :=
    ["unused/1"; "_CHECK_PEP_523"; "_CHECK_METHOD_VERSION_KW"; "_EXPAND_METHOD_KW"; "flush"; "_PY_FRAME_KW"; "_SAVE_RETURN_OFFSET"; "_PUSH_FRAME"].
  Definition guard_conditions : list string :=
    ["tstate -> interp -> eval_frame"; "Py_TYPE ( callable_o ) != & PyMethod_Type"; "! PyFunction_Check ( func )"; "( ( PyFunctionObject * ) func ) -> func_version != func_version"; "! PyStackRef_IsNull ( null )"].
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
End CallKwBoundMethodFailureExtracted__artifact_62225583eda2d68b6678.

Print Assumptions CallKwBoundMethodFailureExtracted__artifact_62225583eda2d68b6678.extracted_failure_region.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized CALL/cache extraction adapter. *)
(** automatic-adapter-schema: effect-ir.call-cache.v1 *)
(** automatic-adapter-sha256: f25b0abd0af6618d4eca20020cf881fd9f711b0d4149582fd40177654ebd6e42 *)
(** adapter-effect-ir-sha256: 3f63e7089fae9db027a5619950d49f62cc7b82c181e8ac57b1e51d79f53e159a *)
(** semantic-contract-id: structural.call.7b2849821244545078cf.v1 *)
(** semantic-contract-sha256: 7b2849821244545078cf1ee406ba57ab89e9f13c2f02ab8edc78d142b32c417e *)
(** proof-schema: proof-schema.observation-refutation.v1 *)
(** proof-goal-sha256: eb5c6574d5417c57a8656dd3ecb9c57ea642ea201a0eb3bfeaca7d22e2aac461 *)
Definition extracted_goal_directed_composition :=
  GoalDirectedRefutation.observation_difference.
