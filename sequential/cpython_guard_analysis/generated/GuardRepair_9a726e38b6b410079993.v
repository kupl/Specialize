From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_9a726e38b6b410079993.
  Import CPythonCallEx.

  Definition repair_identity : string := "9a726e38b6b410079993624c9ce08357059cda94729ee0199a6980cf74854c68".

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_9a726e38b6b410079993.

Print Assumptions GuardRepair_9a726e38b6b410079993.repaired_guard_refinement.
Print Assumptions GuardRepair_9a726e38b6b410079993.repair_excludes_known_failure.
