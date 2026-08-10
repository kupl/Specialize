From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_a362f50df5cc6d6a3bad.
  Import CPythonCallKw.

  Definition mutation_identity : string := "a362f50df5cc6d6a3bad4c22574cdfe013be16994185a8f97a3949b9948645b0".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_a362f50df5cc6d6a3bad.

Print Assumptions GuardMutation_a362f50df5cc6d6a3bad.guard_necessary.
