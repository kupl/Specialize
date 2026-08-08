From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_cdd916d0cf192a0eba01.
  Import CPythonToBool.

  Definition mutation_identity : string := "cdd916d0cf192a0eba01716aa8754ac5501b45cb98d41bcbaedd2d2fdbe5bb41".

  Theorem guard_necessary :
    guard_always_true_without_version stale_truth_state = true /\
    guard_always_true stale_truth_cache stale_truth_state = false /\
    ~ contextual_refinement
        (specialized_always_true_without_version stale_truth_state)
        (generic_to_bool stale_truth_state).
  Proof.
    pose proof always_true_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_cdd916d0cf192a0eba01.

Print Assumptions GuardMutation_cdd916d0cf192a0eba01.guard_necessary.
