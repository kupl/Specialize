From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_c81e0a96641185d50644.
  Import CPythonCallKw.

  Definition mutation_identity : string := "c81e0a96641185d50644cfc672853d082e53da9641cb56fabc13ac81bb3a13d9".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_c81e0a96641185d50644.

Print Assumptions GuardMutation_c81e0a96641185d50644.guard_necessary.
