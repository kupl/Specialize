From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_a6bb34cde2658986f950.
  Import CPythonCallEx.

  Definition repair_identity : string := "a6bb34cde2658986f950836c5e3b5b3098be27f52a16915e349fa6ff27c71a26".

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_a6bb34cde2658986f950.

Print Assumptions GuardRepair_a6bb34cde2658986f950.repaired_guard_refinement.
Print Assumptions GuardRepair_a6bb34cde2658986f950.repair_excludes_known_failure.
