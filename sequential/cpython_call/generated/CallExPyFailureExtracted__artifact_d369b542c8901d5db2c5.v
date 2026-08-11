(** The specialization installation path was checked against Python/specialize.c:2785 (_Py_Specialize_CallFunctionEx). *)
(** Generated source-linked failure-region adapter from
    3.16.0a0 (198a83581cfdcf9f6c4050e3d1567ab49af754eb).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_d369b542c8901d5db2c5.

Import ListNotations.
Open Scope string_scope.

Module CallExPyFailureExtracted__artifact_d369b542c8901d5db2c5.
  Import CPythonCallEx CallExConstructionExtracted__artifact_d369b542c8901d5db2c5.


  Definition proof_binding_source_rule_sha256 : string :=
    "afc90acddee90d9f90fbaed36e42fe92583fa1d99e7be676055699f58017ff9b".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_EX_PY".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "8deccb40d3704a61577ca36fe9055e88cd62bd0a29c3e505e9bf19a22b9330b9".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d227344febf1d7be15380797ed74e64db74d5e24a8d7c4bba46fd3dde6200b68".
  Definition proof_binding_macro_parts_sha256 : string :=
    "5b3409228ce46aab66ec0c92cf7915bcdbc5de1f6c6d19dab56e85dd5f445dae".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "48dff7e2eb5148a8302d5ad53510e8c35fd1b943ec1ba3d3b5387013c9fc7ab9".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "2606bed25187d41d10f9c3728b581a4967c738f443c77e75363a87e7767f48c0".

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "198a83581cfdcf9f6c4050e3d1567ab49af754eb".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5754.
  Definition opcode_name : string := "CALL_EX_PY".
  Definition opcode_number : nat := 152.
  Definition family_name : string := "CALL_FUNCTION_EX".
  Definition deopt_target : string := "CALL_FUNCTION_EX".
  Definition macro_parts : list string :=
    ["_RECORD_4OS"; "unused/1"; "_CHECK_PEP_523"; "_MAKE_CALLARGS_A_TUPLE"; "_CHECK_IS_PY_CALLABLE_EX"; "_PY_FRAME_EX"; "_SAVE_RETURN_OFFSET"; "_PUSH_FRAME"].
  Definition guard_conditions : list string :=
    ["IS_PEP523_HOOKED ( tstate )"; "Py_TYPE ( func ) != & PyFunction_Type"; "( ( PyFunctionObject * ) func ) -> vectorcall != _PyFunction_Vectorcall"].
  Definition witness_state_predicate : string :=
    "exact built-in Python function with default vectorcall, PEP 523 disabled, well-formed CALL_FUNCTION_EX stack, and py_recursion_remaining = 0".
  Definition generic_observation : string :=
    "RecursionError at start_frame".
  Definition specialized_observation : string :=
    "frame result through unchecked _PUSH_FRAME".
  Definition bug_classification : bool := false.

  Theorem extracted_failure_region :
    ex_source_precondition ex_recursion_counterexample /\
    ex_frame_contract ex_recursion_counterexample /\
    guard_call_ex_py ex_recursion_counterexample = true /\
    ~ contextual_refinement
        (specialized_call_ex_py ex_recursion_counterexample)
        (generic_call_ex ex_recursion_counterexample).
  Proof. exact source_call_ex_py_refinement_failure_region. Qed.
End CallExPyFailureExtracted__artifact_d369b542c8901d5db2c5.

Print Assumptions CallExPyFailureExtracted__artifact_d369b542c8901d5db2c5.extracted_failure_region.
