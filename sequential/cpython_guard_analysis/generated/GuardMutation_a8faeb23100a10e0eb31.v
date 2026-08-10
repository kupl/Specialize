From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_a8faeb23100a10e0eb31.
  Import CPythonCallKw.

  Definition mutation_identity : string := "a8faeb23100a10e0eb3149eead5e25dd6dc0b8f2bc2e4eba74bbb21fe2cc563e".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_a8faeb23100a10e0eb31.

Print Assumptions GuardMutation_a8faeb23100a10e0eb31.guard_necessary.
