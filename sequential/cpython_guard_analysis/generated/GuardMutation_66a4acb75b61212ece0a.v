From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_66a4acb75b61212ece0a.
  Import CPythonCallKw.

  Definition mutation_identity : string := "66a4acb75b61212ece0ae8fde9f7fc3a335314bf3d70befdeafc51983160b91c".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_66a4acb75b61212ece0a.

Print Assumptions GuardMutation_66a4acb75b61212ece0a.guard_necessary.
