(** Generated source certificate for CPython 3.14.6+
    (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d); do not edit. *)
From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.
Module CallAllocInitConstructionExtracted__artifact_b7428d127194d9a99c47.
  Import CPythonCallAllocInit.
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition cleanup_contract_name : string :=
    "cached init plus EXIT_INIT_CHECK refines generic type_call".
  Record InstalledInput := {
    installed_state : State;
    installed_init_cache_contract : init_cache_contract installed_state;
  }.
  Theorem source_guard_sufficient : forall input,
    guard_alloc_init_consuming (installed_state input) = true ->
    fast_path_precondition_consuming (installed_state input).
  Proof. intros; apply guard_sufficient_consuming; assumption. Qed.
  Theorem source_refinement : forall input,
    guard_alloc_init_consuming (installed_state input) = true ->
    contextual_refinement (specialized_call_consuming (installed_state input))
      (generic_call (installed_state input)).
  Proof. intros input Hg. apply refinement_consuming; [apply installed_init_cache_contract|exact Hg]. Qed.
  Theorem source_deopt_preservation : forall input,
    guard_alloc_init_consuming (installed_state input) = false ->
    contextual_refinement (generic_call (deopt (installed_state input)))
      (generic_call (installed_state input)).
  Proof. intros input Hguard. apply deopt_preservation_consuming. exact Hguard. Qed.
End CallAllocInitConstructionExtracted__artifact_b7428d127194d9a99c47.
Print Assumptions CallAllocInitConstructionExtracted__artifact_b7428d127194d9a99c47.source_refinement.
