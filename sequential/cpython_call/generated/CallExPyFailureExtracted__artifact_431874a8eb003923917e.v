(** The specialization installation path was checked against Python/specialize.c:2807 (_Py_Specialize_CallFunctionEx). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_431874a8eb003923917e.

Import ListNotations.
Open Scope string_scope.

Module CallExPyFailureExtracted__artifact_431874a8eb003923917e.
  Import CPythonCallEx CallExConstructionExtracted__artifact_431874a8eb003923917e.


  Definition proof_binding_source_rule_sha256 : string :=
    "db4e3ae8541f663decdbc55b83defae024f7ae63a85fa1aa500d78e7d1dd4371".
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
    "0f608c0dc1875551272bf22bc5f2fbe57f1911b9a25ce733f3b152167fa616fc".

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
End CallExPyFailureExtracted__artifact_431874a8eb003923917e.

Print Assumptions CallExPyFailureExtracted__artifact_431874a8eb003923917e.extracted_failure_region.


(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 1ab8563bd2dde1519f8d6d5131c4fb6f238e63ab0e9f4d161bfc92f281c81116 *)
(** adapter-effect-ir-sha256: 439445c9bf4779fb9702dc7d25178400f752eccde2d0b3c098bcf942b2b687ff *)
(** semantic-binding-ir-sha256: 8ca86fd433ec23339c24e4e00a61a4e64e894525fa161e159c94ac52ae2f68dd *)
(** typed-layout-ir-sha256: a3c84787036ae0e328c1b8c7456d8a440f5a8dc50fbf8f68764cee2f43540af4 *)
(** semantic-contract-id: structural-blueprint.70122b1088c9be10a531.v1 *)
(** semantic-contract-sha256: 70122b1088c9be10a531db6acc89b1f404f264dd7a0c4571577c0d04d29d89c0 *)
(** proof-schema: proof-schema.observation-refutation.v1 *)
(** proof-goal-sha256: c5a064b33326cab24019945702eea32fd97cd9f4e4f61d92ffc75830489ae29b *)
Definition extracted_goal_directed_composition :=
  GoalDirectedRefutation.observation_difference.
