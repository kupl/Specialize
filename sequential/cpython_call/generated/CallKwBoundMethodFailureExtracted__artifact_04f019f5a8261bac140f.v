(** The specialization installation path was checked against Python/specialize.c:1814 (specialize_py_call_kw). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted__artifact_04f019f5a8261bac140f.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodFailureExtracted__artifact_04f019f5a8261bac140f.
  Import CPythonCallKw CallKwBoundMethodConstructionExtracted__artifact_04f019f5a8261bac140f.


  Definition proof_binding_source_rule_sha256 : string :=
    "85921f38237c11710fa24e9106f2d346db30a3dcd1058a965e2a5a3ae5630935".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_KW_BOUND_METHOD".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "00a07209a02e71fb197fae40a971854544f63bd4e94acbfd23d79e1d1ad13822".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "92e47661d74f88b437779fdb78ebe8c9d85689df4e043701f3514a7b6c0f04e9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "3fa8419967d4eedc023ce4edffdc7aff22f02038c28aedc9fab6600caadf07dd".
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
    "953b4836f4e2168b2dddc5cfdee655fe9973a5d2f03632171e139902ccd237f5".

  Definition source_version : string := "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5572.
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
End CallKwBoundMethodFailureExtracted__artifact_04f019f5a8261bac140f.

Print Assumptions CallKwBoundMethodFailureExtracted__artifact_04f019f5a8261bac140f.extracted_failure_region.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized CALL/cache extraction adapter. *)
(** automatic-adapter-schema: effect-ir.call-cache.v1 *)
(** automatic-adapter-sha256: d14c5fa1a6aa3e3a04a2ff348ef213aa4728aab2b3cffab3ea2d342817b4bb5f *)
(** adapter-effect-ir-sha256: f2b45d1250a435746dc482ff3cd0e8c59f33d78450a214885a97f02ea1f95567 *)
(** semantic-contract-id: structural.call.ef2d2fdd01c66d6d52ae.v1 *)
(** semantic-contract-sha256: ef2d2fdd01c66d6d52ae4c850dc612a8d86e4d21e3e786b4ef2f926b88e7f414 *)
(** proof-schema: proof-schema.observation-refutation.v1 *)
(** proof-goal-sha256: 89f1b3d7ba1e39ae286b0d73b3a4d18326104a45567feb2b06dc926ba5adedb0 *)
Definition extracted_goal_directed_composition :=
  GoalDirectedRefutation.observation_difference.
