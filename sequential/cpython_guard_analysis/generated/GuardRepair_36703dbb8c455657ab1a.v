From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_36703dbb8c455657ab1a.
  Import CPythonCallEx.

  Definition repair_identity : string := "36703dbb8c455657ab1ae4b77b5d7dc99fccfc251f057ed75278c1815e4e58b1".

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_36703dbb8c455657ab1a.

Print Assumptions GuardRepair_36703dbb8c455657ab1a.repaired_guard_refinement.
Print Assumptions GuardRepair_36703dbb8c455657ab1a.repair_excludes_known_failure.
