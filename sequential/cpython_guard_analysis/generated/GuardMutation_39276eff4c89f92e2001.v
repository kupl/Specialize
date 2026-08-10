From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_39276eff4c89f92e2001.
  Import CPythonToBool.

  Definition mutation_identity : string := "39276eff4c89f92e2001ac1de368083345767ad0203befc8ba9478775dc88991".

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
End GuardMutation_39276eff4c89f92e2001.

Print Assumptions GuardMutation_39276eff4c89f92e2001.guard_necessary.
