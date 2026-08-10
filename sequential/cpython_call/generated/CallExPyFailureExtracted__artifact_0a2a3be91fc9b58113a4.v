(** The specialization installation path was checked against Python/specialize.c:2807 (_Py_Specialize_CallFunctionEx). *)
(** Generated source-linked failure-region adapter from
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_0a2a3be91fc9b58113a4.

Import ListNotations.
Open Scope string_scope.

Module CallExPyFailureExtracted__artifact_0a2a3be91fc9b58113a4.
  Import CPythonCallEx CallExConstructionExtracted__artifact_0a2a3be91fc9b58113a4.


  Definition proof_binding_source_rule_sha256 : string :=
    "3efa34ef274c4f050be34900e83ea5a52763c23cb6101c5d2b6a00928d005395".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_EX_PY".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "9624c8938dda4f81651cc14b2b9b859c3e54bfc936c3c7d482a7749db3e57963".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d227344febf1d7be15380797ed74e64db74d5e24a8d7c4bba46fd3dde6200b68".
  Definition proof_binding_macro_parts_sha256 : string :=
    "5b3409228ce46aab66ec0c92cf7915bcdbc5de1f6c6d19dab56e85dd5f445dae".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "08bdc5c87d58b9358b4df65a4ce0a5596579a5d6075cb0ac3d3e56662fbc0b34".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "6a0504aae04f609be2d98144df309e31f8d0bd96e34cfe814bd79972f28e3b65".

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5801.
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
End CallExPyFailureExtracted__artifact_0a2a3be91fc9b58113a4.

Print Assumptions CallExPyFailureExtracted__artifact_0a2a3be91fc9b58113a4.extracted_failure_region.
