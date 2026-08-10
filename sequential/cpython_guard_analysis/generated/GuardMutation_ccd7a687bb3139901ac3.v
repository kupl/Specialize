From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ccd7a687bb3139901ac3.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "ccd7a687bb3139901ac309057e815087ec4f6500aa2b4fe1c952cda9d5231ce1".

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
End GuardMutation_ccd7a687bb3139901ac3.

Print Assumptions GuardMutation_ccd7a687bb3139901ac3.guard_necessary.
