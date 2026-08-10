From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5c472032c92e918094d5.
  Import CPythonToBool.

  Definition mutation_identity : string := "5c472032c92e918094d56f34f6f160e62d59adf56871f9deb5447e8cae1fd199".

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
End GuardMutation_5c472032c92e918094d5.

Print Assumptions GuardMutation_5c472032c92e918094d5.guard_necessary.
