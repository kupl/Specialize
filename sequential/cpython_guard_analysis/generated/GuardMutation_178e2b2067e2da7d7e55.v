From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_178e2b2067e2da7d7e55.
  Import CPythonCallKw.

  Definition mutation_identity : string := "178e2b2067e2da7d7e551ffb8cdad7f86d007138ac65090c6d6158712c3b14df".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_178e2b2067e2da7d7e55.

Print Assumptions GuardMutation_178e2b2067e2da7d7e55.guard_necessary.
