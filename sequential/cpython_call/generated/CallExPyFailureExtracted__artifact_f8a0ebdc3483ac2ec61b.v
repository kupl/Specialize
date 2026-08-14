(** The specialization installation path was checked against Python/specialize.c:2807 (_Py_Specialize_CallFunctionEx). *)
From CRIS.cpython_common Require Import Refutation.
(** Generated source-linked failure-region adapter from
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38).  This theorem does
    not classify the CPython implementation as a bug.  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_f8a0ebdc3483ac2ec61b.

Import ListNotations.
Open Scope string_scope.

Module CallExPyFailureExtracted__artifact_f8a0ebdc3483ac2ec61b.
  Import CPythonCallEx CallExConstructionExtracted__artifact_f8a0ebdc3483ac2ec61b.


  Definition proof_binding_source_rule_sha256 : string :=
    "a9215948881aad9748dca858a3f1668065ec1093a739994030bbc43f8134c173".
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
    "08bdc5c87d58b9358b4df65a4ce0a5596579a5d6075cb0ac3d3e56662fbc0b34".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "35ebd29d7ad1c4d50323654b287b56707f765b42f0cb836de414cc3575a0620f".

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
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
End CallExPyFailureExtracted__artifact_f8a0ebdc3483ac2ec61b.

Print Assumptions CallExPyFailureExtracted__artifact_f8a0ebdc3483ac2ec61b.extracted_failure_region.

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
