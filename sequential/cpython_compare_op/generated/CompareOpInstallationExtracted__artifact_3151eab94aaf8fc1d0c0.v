(** Generated from CPython installation target provenance.
    Source: Python/specialize.c:2569
    (_Py_Specialize_CompareOp); do not edit. *)
From Stdlib Require Import String Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Open Scope string_scope.

Module CompareOpInstallationExtracted__artifact_3151eab94aaf8fc1d0c0.
  Import CPythonCompareOp.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition source_file : string := "Python/specialize.c".
  Definition install_call_line : nat := 2578.
  Definition assignment_line : nat := 2569.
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
End CompareOpInstallationExtracted__artifact_3151eab94aaf8fc1d0c0.

Print Assumptions
  CompareOpInstallationExtracted__artifact_3151eab94aaf8fc1d0c0.false_branch_implies_string_selector_valid.
Print Assumptions
  CompareOpInstallationExtracted__artifact_3151eab94aaf8fc1d0c0.certified_string_state_preserved.
