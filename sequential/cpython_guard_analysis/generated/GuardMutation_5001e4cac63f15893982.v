From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_5001e4cac63f15893982.
  Import CPythonCallKw.

  Definition mutation_identity : string := "5001e4cac63f1589398217622f5f155f1f1bbf79572dd6ad29a7e9024cb14389".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_5001e4cac63f15893982.

Print Assumptions GuardMutation_5001e4cac63f15893982.guard_necessary.
