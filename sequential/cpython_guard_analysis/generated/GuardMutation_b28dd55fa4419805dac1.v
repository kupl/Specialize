From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_b28dd55fa4419805dac1.
  Import CPythonCallKw.

  Definition mutation_identity : string := "b28dd55fa4419805dac1af8c51009c4fda39508d5e496d213273740ad28ca2f3".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_b28dd55fa4419805dac1.

Print Assumptions GuardMutation_b28dd55fa4419805dac1.guard_necessary.
