(** Generated source certificate for CPython 3.14.6
    (c63aec69bd59c55314c06c23f4c22c03de76fe45); do not edit. *)
From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.
Module CallAllocInitConstructionExtracted__artifact_e30e16ca3cc37702dc1f.
  Import CPythonCallAllocInit.
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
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
End CallAllocInitConstructionExtracted__artifact_e30e16ca3cc37702dc1f.
Print Assumptions CallAllocInitConstructionExtracted__artifact_e30e16ca3cc37702dc1f.source_refinement.
