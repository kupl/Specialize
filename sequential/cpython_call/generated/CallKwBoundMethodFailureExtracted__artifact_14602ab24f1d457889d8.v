(** The specialization installation path was checked against Python/specialize.c:1814 (specialize_py_call_kw). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwBoundMethodConstructionExtracted__artifact_14602ab24f1d457889d8.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodFailureExtracted__artifact_14602ab24f1d457889d8.
  Import CPythonCallKw CallKwBoundMethodConstructionExtracted__artifact_14602ab24f1d457889d8.


  Definition proof_binding_source_rule_sha256 : string :=
    "e1d94992a9e4cfbfdc21cdfc390faf0c204e463defb6d91982550ede8c659544".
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
    "e68c1742f76080304d7fc36ec7a8675cc286c8e80b1497cd54bea240a2874aa4".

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
End CallKwBoundMethodFailureExtracted__artifact_14602ab24f1d457889d8.

Print Assumptions CallKwBoundMethodFailureExtracted__artifact_14602ab24f1d457889d8.extracted_failure_region.


(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: be9b3880a007d7afd1ebee340a3566d1b22eaed14772eaae608fba330e3068af *)
(** adapter-effect-ir-sha256: e04d9b6137db61cc37adc779a749b1e6ca87273956389b5987ee94ef55e6ea8e *)
(** semantic-binding-ir-sha256: 75ed89c5b0ad91da5275b4a8bfb8cb0308d21e252aaae6515760229579a5f03c *)
(** typed-layout-ir-sha256: 6859451532106b2781e3a2f97478760cdafc62bdd5a04d460b581dae919d4425 *)
(** semantic-contract-id: structural-blueprint.164fd23acf4b6a7eb165.v1 *)
(** semantic-contract-sha256: 164fd23acf4b6a7eb1658bbd1c9e8417ac932d6fde32033c98fcd5afbf5c4f31 *)
(** proof-schema: proof-schema.observation-refutation.v1 *)
(** proof-goal-sha256: 87cffa130264979d3bb452194dad2619fc627d82445bfa56b091e6b2dee47a1c *)
Definition extracted_goal_directed_composition :=
  GoalDirectedRefutation.observation_difference.
