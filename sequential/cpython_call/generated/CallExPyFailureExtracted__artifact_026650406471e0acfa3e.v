(** The specialization installation path was checked against Python/specialize.c:2807 (_Py_Specialize_CallFunctionEx). *)
From CRIS.cpython_common Require Import MetaTemplates.
(** Generated source-linked failure-region adapter from
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_026650406471e0acfa3e.

Import ListNotations.
Open Scope string_scope.

Module CallExPyFailureExtracted__artifact_026650406471e0acfa3e.
  Import CPythonCallEx CallExConstructionExtracted__artifact_026650406471e0acfa3e.


  Definition proof_binding_source_rule_sha256 : string :=
    "d4b9b89922f21ad707bac7cb12efb3762e136a439e83f96e0796eabfa793be78".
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
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d227344febf1d7be15380797ed74e64db74d5e24a8d7c4bba46fd3dde6200b68".
  Definition proof_binding_macro_parts_sha256 : string :=
    "5b3409228ce46aab66ec0c92cf7915bcdbc5de1f6c6d19dab56e85dd5f445dae".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "e9db1b2e3889d09679ed3325649b73a8cfed5364ad23c655c599281d6a2bc8bb".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "0d7ea04a321e7a1b42d23467fc9932732aa4a375f44ff1aa2ce5bd2b8141400e".

  Definition source_version : string := "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5793.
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
End CallExPyFailureExtracted__artifact_026650406471e0acfa3e.

Print Assumptions CallExPyFailureExtracted__artifact_026650406471e0acfa3e.extracted_failure_region.

(** meta.frame-entry-specialization.v1 *)
Definition extracted_meta_template_lifting := FrameEntrySpecialization.conditional_refinement.
