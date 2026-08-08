From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_6f7f6f9de18e47cb1f8f.
  Import CPythonCallKw.

  Definition mutation_identity : string := "6f7f6f9de18e47cb1f8f9097b56e82056fbaaa6681fc8c2ef16ce58a8a8064be".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_6f7f6f9de18e47cb1f8f.

Print Assumptions GuardMutation_6f7f6f9de18e47cb1f8f.guard_necessary.
