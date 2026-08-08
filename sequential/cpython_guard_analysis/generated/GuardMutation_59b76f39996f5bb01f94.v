From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_59b76f39996f5bb01f94.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "59b76f39996f5bb01f9405f52020914f78431393bbfc1cef440e3fc1ec5abc9d".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsExactness LoadModule module_subclass_cache module_subclass_state = true /\
    guard_load_global LoadModule module_subclass_cache module_subclass_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsExactness LoadModule module_subclass_cache module_subclass_state)
        (generic_load_global module_subclass_state).
  Proof.
    pose proof module_exactness_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_59b76f39996f5bb01f94.

Print Assumptions GuardMutation_59b76f39996f5bb01f94.guard_necessary.
