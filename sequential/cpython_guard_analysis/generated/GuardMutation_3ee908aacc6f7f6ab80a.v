From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_3ee908aacc6f7f6ab80a.
  Import CPythonCallKw.

  Definition mutation_identity : string := "3ee908aacc6f7f6ab80ac845587ebd559ef91fd24580fe3c0f64d4d21f3e36da".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_3ee908aacc6f7f6ab80a.

Print Assumptions GuardMutation_3ee908aacc6f7f6ab80a.guard_necessary.
