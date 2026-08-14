From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_6c2151823472aac6f3ce.
  Import CPythonCallKw.

  Definition mutation_identity : string := "6c2151823472aac6f3ce7f9bdb55d41d2a211c7031c506faf71a3a8ca123720b".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_6c2151823472aac6f3ce.

Print Assumptions GuardMutation_6c2151823472aac6f3ce.guard_necessary.
