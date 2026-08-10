From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_275b3ef664b50d687f1a.
  Import CPythonCallKw.

  Definition mutation_identity : string := "275b3ef664b50d687f1addede1394bfbdc1b4584ef19f57d70d2cc942f11d335".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_275b3ef664b50d687f1a.

Print Assumptions GuardMutation_275b3ef664b50d687f1a.guard_necessary.
