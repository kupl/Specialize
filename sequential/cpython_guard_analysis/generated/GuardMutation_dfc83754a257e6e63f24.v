From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_dfc83754a257e6e63f24.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "dfc83754a257e6e63f241812dc108bc8cf8dfbb04745460938f92c3d8e9d61e6".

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
End GuardMutation_dfc83754a257e6e63f24.

Print Assumptions GuardMutation_dfc83754a257e6e63f24.guard_necessary.
