(** Generated source certificate for CPython 3.16.0a0
    (87b120fdb58afd8f7cb79daa87122334e295b70c); do not edit. *)
From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.
Module CallAllocInitConstructionExtracted__artifact_dd5d0e16cc1537bb7b95.
  Import CPythonCallAllocInit.
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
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
End CallAllocInitConstructionExtracted__artifact_dd5d0e16cc1537bb7b95.
Print Assumptions CallAllocInitConstructionExtracted__artifact_dd5d0e16cc1537bb7b95.source_refinement.
