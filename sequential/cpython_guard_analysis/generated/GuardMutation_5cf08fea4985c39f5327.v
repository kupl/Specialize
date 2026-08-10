From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5cf08fea4985c39f5327.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "5cf08fea4985c39f532725e8aa4abb3dac0fcdf09461ab6e977d49b5235e9971".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsExactness LoadBuiltin builtin_globals_subclass_cache builtin_globals_subclass_state = true /\
    guard_load_global LoadBuiltin builtin_globals_subclass_cache builtin_globals_subclass_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsExactness LoadBuiltin builtin_globals_subclass_cache builtin_globals_subclass_state)
        (generic_load_global builtin_globals_subclass_state).
  Proof.
    pose proof builtin_globals_exactness_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_5cf08fea4985c39f5327.

Print Assumptions GuardMutation_5cf08fea4985c39f5327.guard_necessary.
