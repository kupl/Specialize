From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_870eb4ebe4a52ed54973.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "870eb4ebe4a52ed54973967860abb7bca13dac1a762f6605cc6594ddfcc872ae".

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
End GuardMutation_870eb4ebe4a52ed54973.

Print Assumptions GuardMutation_870eb4ebe4a52ed54973.guard_necessary.
