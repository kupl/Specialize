(** Generated from CPython installation target provenance.
    Source: Python/specialize.c:2776
    (_Py_Specialize_CompareOp); do not edit. *)
From Stdlib Require Import String Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Open Scope string_scope.

Module CompareOpInstallationExtracted__artifact_db6f84ad58622acb4fb2.
  Import CPythonCompareOp.

  Definition source_version : string := "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition source_file : string := "Python/specialize.c".
  Definition install_call_line : nat := 2785.
  Definition assignment_line : nat := 2776.
  Definition source_condition : string :=
    "cmp != Py_EQ && cmp != Py_NE".
  Definition source_branch_taken : bool := false.
  Definition normalized_invariant : string :=
    "comparison-is-eq-or-ne".

  (** Rocq interpretation of the extracted C rejection condition
      [cmp != Py_EQ && cmp != Py_NE].  The target assignment occurs on its
      false branch. *)
  Definition source_rejects_selector (op : comparison) : bool :=
    match op with
    | CEq | CNe => false
    | _ => true
    end.

  Theorem false_branch_implies_string_selector_valid :
    forall op,
      source_rejects_selector op = false ->
      selector_valid CString op.
  Proof.
    intros op Hbranch.
    destruct op; simpl in Hbranch; try discriminate;
      unfold selector_valid; auto.
  Qed.

  Record InstalledStringInput : Type := {
    installed_string_state : State;
    installed_string_branch :
      source_rejects_selector (compare_op installed_string_state) = false;
  }.

  Definition certify_string_installation
      (input : InstalledStringInput) : CertifiedInput CString :=
    {| input_state := installed_string_state input;
       input_selector_valid :=
         false_branch_implies_string_selector_valid
           (compare_op (installed_string_state input))
           (installed_string_branch input) |}.

  Definition certify_int_installation (s : State) : CertifiedInput CInt :=
    @Build_CertifiedInput CInt s I.

  Definition certify_float_installation (s : State) : CertifiedInput CFloat :=
    @Build_CertifiedInput CFloat s I.

  Theorem certified_string_state_preserved :
    forall input,
      input_state CString (certify_string_installation input) =
        installed_string_state input.
  Proof. reflexivity. Qed.

  Theorem certified_int_state_preserved :
    forall s, input_state CInt (certify_int_installation s) = s.
  Proof. reflexivity. Qed.

  Theorem certified_float_state_preserved :
    forall s, input_state CFloat (certify_float_installation s) = s.
  Proof. reflexivity. Qed.
End CompareOpInstallationExtracted__artifact_db6f84ad58622acb4fb2.

Print Assumptions
  CompareOpInstallationExtracted__artifact_db6f84ad58622acb4fb2.false_branch_implies_string_selector_valid.
Print Assumptions
  CompareOpInstallationExtracted__artifact_db6f84ad58622acb4fb2.certified_string_state_preserved.
