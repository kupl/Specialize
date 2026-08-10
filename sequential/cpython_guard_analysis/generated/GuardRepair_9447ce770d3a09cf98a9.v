From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_9447ce770d3a09cf98a9.
  Import CPythonCallEx.

  Definition repair_identity : string := "9447ce770d3a09cf98a98ca165f9878dbf9b1dffcb5d0319bcead4a51cfb1500".

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_9447ce770d3a09cf98a9.

Print Assumptions GuardRepair_9447ce770d3a09cf98a9.repaired_guard_refinement.
Print Assumptions GuardRepair_9447ce770d3a09cf98a9.repair_excludes_known_failure.
