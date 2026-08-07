(** The specialization installation path was checked against Python/specialize.c:2132 (specialize_py_call_kw). *)
(** Generated source-linked failure-region adapter from
    3.14.6+ (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted__artifact_6d9747fb61999138d200.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodFailureExtracted__artifact_6d9747fb61999138d200.
  Import CPythonCallKw CallKwBoundMethodConstructionExtracted__artifact_6d9747fb61999138d200.


  Definition proof_binding_source_rule_sha256 : string :=
    "68d0ab797aa8a48ef1a52a6a4f8410786d5bfb64c3e711c5f728185a2394ea18".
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
  Definition proof_binding_guard_facts_sha256 : string :=
    "d7b24ebcad8fa0e5d3bb9e8f7f5f5ebd7903f29875767fba7e9e6e830ff9ed8c".
  Definition proof_binding_macro_parts_sha256 : string :=
    "41de53b537a8202226e326b38b446afab2c4033291711c9286f039f2785f844a".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "2d64adbeff4bcc81bdfb6e945c3d1f24d1c5ae6db5ea8d0f2d9a40b34ee3c1a8".

  Definition source_version : string := "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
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
End CallKwBoundMethodFailureExtracted__artifact_6d9747fb61999138d200.

Print Assumptions CallKwBoundMethodFailureExtracted__artifact_6d9747fb61999138d200.extracted_failure_region.
