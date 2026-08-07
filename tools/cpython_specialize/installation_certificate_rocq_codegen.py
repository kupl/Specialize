from __future__ import annotations

from .installation_certificates import InstallationCertificateReport


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def generate_installation_certificate_rocq(
    report: InstallationCertificateReport,
) -> str:
    certificate = report.compare_selector
    return f'''(** Generated from CPython installation target provenance.
    Source: {certificate.source_file}:{certificate.assignment_line}
    ({certificate.function}); do not edit. *)
From Stdlib Require Import String Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Open Scope string_scope.

Module CompareOpInstallationExtracted.
  Import CPythonCompareOp.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition source_file : string := {_rocq_string(certificate.source_file)}.
  Definition install_call_line : nat := {certificate.install_call_line}.
  Definition assignment_line : nat := {certificate.assignment_line}.
  Definition source_condition : string :=
    {_rocq_string(certificate.source_condition)}.
  Definition source_branch_taken : bool := false.
  Definition normalized_invariant : string :=
    {_rocq_string(certificate.normalized_invariant)}.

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

  Record InstalledStringInput : Type := {{
    installed_string_state : State;
    installed_string_branch :
      source_rejects_selector (compare_op installed_string_state) = false;
  }}.

  Definition certify_string_installation
      (input : InstalledStringInput) : CertifiedInput CString :=
    {{| input_state := installed_string_state input;
       input_selector_valid :=
         false_branch_implies_string_selector_valid
           (compare_op (installed_string_state input))
           (installed_string_branch input) |}}.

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
End CompareOpInstallationExtracted.

Print Assumptions
  CompareOpInstallationExtracted.false_branch_implies_string_selector_valid.
Print Assumptions
  CompareOpInstallationExtracted.certified_string_state_preserved.
'''
