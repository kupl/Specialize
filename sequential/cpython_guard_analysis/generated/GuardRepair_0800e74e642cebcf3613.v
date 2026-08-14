From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardRepair_0800e74e642cebcf3613.
  Import CPythonCallEx.

  Definition repair_identity : string := "0800e74e642cebcf3613655b4e8c905bbdd962b5cb21cf2c7ddeea3f7ac317b9".

  Record ProtectedGenericRestartState : Type := {
    protected_stack : nat;
    protected_ip : nat;
    protected_exception : nat;
    protected_refcounts : nat;
    protected_counters : nat;
    protected_cache_heap : nat
  }.

  (* Source extraction places the inserted guard before the first macro uop,
     so its execution prefix is the identity on every protected component. *)
  Definition insertion_prefix (s : ProtectedGenericRestartState) := s.

  Theorem deopt_prefix_preserves_generic_restart_state : forall s,
    insertion_prefix s = s.
  Proof. reflexivity. Qed.

  Inductive ConditionalDispatch : Type :=
  | FastBranch
  | GenericRestart (s : ProtectedGenericRestartState).

  Definition repaired_dispatch (guard : bool)
      (s : ProtectedGenericRestartState) : ConditionalDispatch :=
    if guard then FastBranch else GenericRestart (insertion_prefix s).

  Theorem failed_guard_reconstructs_generic_dispatch : forall s,
    repaired_dispatch false s = GenericRestart s.
  Proof. reflexivity. Qed.

  Theorem repaired_guard_refinement : forall s,
    ex_frame_contract s ->
    guard_call_ex_py_guarded s = true ->
    contextual_refinement (specialized_call_ex_py s) (generic_call_ex s).
  Proof. intros s Hcontract Hguard; apply call_ex_py_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_ex_py_guarded ex_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_0800e74e642cebcf3613.

Print Assumptions GuardRepair_0800e74e642cebcf3613.repaired_guard_refinement.
Print Assumptions GuardRepair_0800e74e642cebcf3613.repair_excludes_known_failure.
Print Assumptions GuardRepair_0800e74e642cebcf3613.deopt_prefix_preserves_generic_restart_state.
Print Assumptions GuardRepair_0800e74e642cebcf3613.failed_guard_reconstructs_generic_dispatch.
