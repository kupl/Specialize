(** Generated source certificate for CPython 3.15.0rc1+dev
    (f20b504b17d1b35a1404b80ff3578dc9e4762660); do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
Module BinaryOpExtendConstructionExtracted__artifact_0cb0b280ef7400ea4055.
  Import CPythonBinaryOpExtend.
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition descriptor_layout_protocol : string :=
    "guard-or-exact-types-seven-field".
  Definition descriptor_table_sha256 : string :=
    "cde21001d93a24f1dad2293b4b22159a628aae3b39099337f1b388ea40e0c252".
  Definition descriptor_count : nat := 40.
  Definition generic_success_cleanup_protocol : string :=
    "retained-inputs+cleanup-uops".
  Definition guard_exit_primitive : string := "EXIT_IF".
  Definition action_error_primitive : string :=
    "ERROR_NO_POP".
  Definition action_contract_name : string :=
    "descriptor action refines _PyEval_BinaryOps[oparg] under descriptor guard".
  Record InstalledInput := {
    installed_state : State;
    installed_stack_shape : exists rhs lhs rest,
      stack installed_state = rhs :: lhs :: rest;
    installed_action_contract : action_contract installed_state;
  }.
  Theorem source_guard_sufficient : forall input,
    guard_extend (installed_state input) = true ->
    fast_path_precondition (installed_state input).
  Proof. intros input Hg. apply guard_sufficient; [exact Hg|apply installed_stack_shape]. Qed.
  Theorem source_refinement : forall input,
    guard_extend (installed_state input) = true ->
    contextual_refinement (specialized_extend (installed_state input))
      (generic_binary_op (installed_state input)).
  Proof. intros input Hg. apply refinement; [apply installed_action_contract|exact Hg]. Qed.
  Theorem source_deopt_preservation : forall input,
    guard_extend (installed_state input) = false ->
    contextual_refinement (generic_binary_op (deopt (installed_state input)))
      (generic_binary_op (installed_state input)).
  Proof. intros input Hguard. apply deopt_preservation. exact Hguard. Qed.
End BinaryOpExtendConstructionExtracted__artifact_0cb0b280ef7400ea4055.
Print Assumptions BinaryOpExtendConstructionExtracted__artifact_0cb0b280ef7400ea4055.source_refinement.
