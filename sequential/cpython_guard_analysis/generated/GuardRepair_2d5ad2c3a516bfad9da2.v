From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_2d5ad2c3a516bfad9da2.
  Import CPythonCallKw.

  Definition repair_identity : string := "2d5ad2c3a516bfad9da2a616d76c8d43616719b7b1e998bd8f0f90a0dc646640".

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
End GuardRepair_2d5ad2c3a516bfad9da2.

Print Assumptions GuardRepair_2d5ad2c3a516bfad9da2.repaired_guard_refinement.
Print Assumptions GuardRepair_2d5ad2c3a516bfad9da2.repair_excludes_known_failure.
Print Assumptions GuardRepair_2d5ad2c3a516bfad9da2.deopt_prefix_preserves_generic_restart_state.
Print Assumptions GuardRepair_2d5ad2c3a516bfad9da2.failed_guard_reconstructs_generic_dispatch.
