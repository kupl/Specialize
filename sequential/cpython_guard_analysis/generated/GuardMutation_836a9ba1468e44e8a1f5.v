From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_836a9ba1468e44e8a1f5.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "836a9ba1468e44e8a1f58c43e0821e4297d702e34c360c4ef2110f22dd821c52".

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
End GuardMutation_836a9ba1468e44e8a1f5.

Print Assumptions GuardMutation_836a9ba1468e44e8a1f5.guard_necessary.
