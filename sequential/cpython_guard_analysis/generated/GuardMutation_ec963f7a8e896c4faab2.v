From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_ec963f7a8e896c4faab2.
  Import CPythonCallKw.

  Definition mutation_identity : string := "ec963f7a8e896c4faab2ceaaeaccb75abcddbf1a8aa9efbbb932bff79e1ab1b2".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_ec963f7a8e896c4faab2.

Print Assumptions GuardMutation_ec963f7a8e896c4faab2.guard_necessary.
