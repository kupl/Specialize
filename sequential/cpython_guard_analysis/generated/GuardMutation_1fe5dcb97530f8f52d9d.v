From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_1fe5dcb97530f8f52d9d.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "1fe5dcb97530f8f52d9d48ea4ba35a222049389d13ccf530cf6f17f360165054".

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
End GuardMutation_1fe5dcb97530f8f52d9d.

Print Assumptions GuardMutation_1fe5dcb97530f8f52d9d.guard_necessary.
