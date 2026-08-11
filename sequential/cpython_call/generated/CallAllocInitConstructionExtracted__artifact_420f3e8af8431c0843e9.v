(** Generated source certificate for CPython 3.15.0b4
    (0a6fa6274a6c0ab38758302e85e1625920dbd2ad); do not edit. *)
From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.
Module CallAllocInitConstructionExtracted__artifact_420f3e8af8431c0843e9.
  Import CPythonCallAllocInit.
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition cleanup_contract_name : string :=
    "cached init plus EXIT_INIT_CHECK refines generic type_call".
  Record InstalledInput := {
    installed_state : State;
    installed_init_cache_contract : init_cache_contract installed_state;
  }.
  Theorem source_guard_sufficient : forall input,
    guard_alloc_init (installed_state input) = true ->
    fast_path_precondition (installed_state input).
  Proof. intros; apply guard_sufficient; assumption. Qed.
  Theorem source_refinement : forall input,
    guard_alloc_init (installed_state input) = true ->
    contextual_refinement (specialized_call (installed_state input))
      (generic_call (installed_state input)).
  Proof. intros input Hg. apply refinement; [apply installed_init_cache_contract|exact Hg]. Qed.
  Theorem source_deopt_preservation : forall input,
    guard_alloc_init (installed_state input) = false ->
    contextual_refinement (generic_call (deopt (installed_state input)))
      (generic_call (installed_state input)).
  Proof. intros input Hguard. apply deopt_preservation. exact Hguard. Qed.
End CallAllocInitConstructionExtracted__artifact_420f3e8af8431c0843e9.
Print Assumptions CallAllocInitConstructionExtracted__artifact_420f3e8af8431c0843e9.source_refinement.
