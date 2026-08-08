From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_762252ea767ad71ba76e.
  Import CPythonCallKw.

  Definition mutation_identity : string := "762252ea767ad71ba76e6438c8e7eb03958aa0d2813a6777977e698d85c41cec".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_762252ea767ad71ba76e.

Print Assumptions GuardMutation_762252ea767ad71ba76e.guard_necessary.
