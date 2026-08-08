(** The specialization installation path was checked against Python/specialize.c:1824 (specialize_py_call_kw). *)
(** Generated source-linked failure-region adapter from
    3.16.0a0 (3e12d54923814dcca2a228d8f2bd0c69081d4974).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted__artifact_1215abf37d72e6e10365.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodFailureExtracted__artifact_1215abf37d72e6e10365.
  Import CPythonCallKw CallKwBoundMethodConstructionExtracted__artifact_1215abf37d72e6e10365.


  Definition proof_binding_source_rule_sha256 : string :=
    "e7ede4d65f9443f8f90b693ec286afe4316b0155f47c8da7dd575ed3fb64eb6d".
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
  Definition proof_binding_guard_facts_sha256 : string :=
    "92e47661d74f88b437779fdb78ebe8c9d85689df4e043701f3514a7b6c0f04e9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "3fa8419967d4eedc023ce4edffdc7aff22f02038c28aedc9fab6600caadf07dd".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "4a88591533b389c63301f1c5f7ec3b3792bd27a3161113259f7a0b81e463af2b".

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "3e12d54923814dcca2a228d8f2bd0c69081d4974".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5533.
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
End CallKwBoundMethodFailureExtracted__artifact_1215abf37d72e6e10365.

Print Assumptions CallKwBoundMethodFailureExtracted__artifact_1215abf37d72e6e10365.extracted_failure_region.
