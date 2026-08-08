From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_493136e90ea913832002.
  Import CPythonCallEx.

  Definition repair_identity : string := "493136e90ea9138320027f7060e82d0992315c2de0c1211c18b31a915204b2df".

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_493136e90ea913832002.

Print Assumptions GuardRepair_493136e90ea913832002.repaired_guard_refinement.
Print Assumptions GuardRepair_493136e90ea913832002.repair_excludes_known_failure.
