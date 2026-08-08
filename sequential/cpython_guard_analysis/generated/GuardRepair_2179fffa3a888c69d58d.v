From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_2179fffa3a888c69d58d.
  Import CPythonCallEx.

  Definition repair_identity : string := "2179fffa3a888c69d58da002a306d375777e2bd404223e1e4aa4ba92be3cfc19".

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_2179fffa3a888c69d58d.

Print Assumptions GuardRepair_2179fffa3a888c69d58d.repaired_guard_refinement.
Print Assumptions GuardRepair_2179fffa3a888c69d58d.repair_excludes_known_failure.
