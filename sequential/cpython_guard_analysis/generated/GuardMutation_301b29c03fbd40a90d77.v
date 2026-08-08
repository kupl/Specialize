From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_301b29c03fbd40a90d77.
  Import CPythonCallKw.

  Definition mutation_identity : string := "301b29c03fbd40a90d7740d83be705b8e7479d6c1a05ad03c9ba49e11c23e0c4".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_301b29c03fbd40a90d77.

Print Assumptions GuardMutation_301b29c03fbd40a90d77.guard_necessary.
