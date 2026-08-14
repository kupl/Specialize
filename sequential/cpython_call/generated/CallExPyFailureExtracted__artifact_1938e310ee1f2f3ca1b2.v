(** The specialization installation path was checked against Python/specialize.c:2785 (_Py_Specialize_CallFunctionEx). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.16.0a0 (cd98657f0a8767e44c1db40dadedb5e278f7bdac).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_1938e310ee1f2f3ca1b2.

Import ListNotations.
Open Scope string_scope.

Module CallExPyFailureExtracted__artifact_1938e310ee1f2f3ca1b2.
  Import CPythonCallEx CallExConstructionExtracted__artifact_1938e310ee1f2f3ca1b2.


  Definition proof_binding_source_rule_sha256 : string :=
    "1b18a417343690cf76f9a2924529641c9dd0747f9b5b016d0180c4957e9c38d3".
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
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d227344febf1d7be15380797ed74e64db74d5e24a8d7c4bba46fd3dde6200b68".
  Definition proof_binding_macro_parts_sha256 : string :=
    "5b3409228ce46aab66ec0c92cf7915bcdbc5de1f6c6d19dab56e85dd5f445dae".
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
    "32e26d3d38c78fc1b2c8093f9792eb2c719a1ec426e5a19d665bc06443f4902b".

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "cd98657f0a8767e44c1db40dadedb5e278f7bdac".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5759.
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
End CallExPyFailureExtracted__artifact_1938e310ee1f2f3ca1b2.

Print Assumptions CallExPyFailureExtracted__artifact_1938e310ee1f2f3ca1b2.extracted_failure_region.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized CALL/cache extraction adapter. *)
(** automatic-adapter-schema: effect-ir.call-cache.v1 *)
(** automatic-adapter-sha256: 93cd4172cb2a9c4a874cf012e3bed897dbd844f89698dc5c076db4e25489ca2f *)
(** adapter-effect-ir-sha256: c3d554d69bb3f85d85735e07a136db66d146d4835c5d54e72879760f707f007e *)
(** semantic-contract-id: structural.call.ba99a7e6075de1f6bf19.v1 *)
(** semantic-contract-sha256: ba99a7e6075de1f6bf1989c1dfbca7f4431b087f1b05e097e0e344246ae84390 *)
(** proof-schema: proof-schema.observation-refutation.v1 *)
(** proof-goal-sha256: aef6a6f818a2cf2460bf44ed086e834a373c561d9ed9ba5a6f44d72ca1bbd3d4 *)
Definition extracted_goal_directed_composition :=
  GoalDirectedRefutation.observation_difference.
