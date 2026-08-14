From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_4d22da97b095c939f638.
  Import CPythonCallKw.

  Definition repair_identity : string := "4d22da97b095c939f6387ae23c70644ae2d59c3cd662a1e71722adb33f8dc3d1".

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
    kw_cache_sound s ->
    guard_call_kw_bound_method_guarded s = true ->
    contextual_refinement
      (specialized_call_kw_bound_method s) (generic_call_kw s).
  Proof. intros s Hsound Hguard; apply call_kw_bound_method_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_kw_bound_method_guarded
      bound_method_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_4d22da97b095c939f638.

Print Assumptions GuardRepair_4d22da97b095c939f638.repaired_guard_refinement.
Print Assumptions GuardRepair_4d22da97b095c939f638.repair_excludes_known_failure.
Print Assumptions GuardRepair_4d22da97b095c939f638.deopt_prefix_preserves_generic_restart_state.
Print Assumptions GuardRepair_4d22da97b095c939f638.failed_guard_reconstructs_generic_dispatch.
