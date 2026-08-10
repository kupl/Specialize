From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_ad39b0ea475ece2085bb.
  Import CPythonCallKw.

  Definition mutation_identity : string := "ad39b0ea475ece2085bb9e35b140999dda94492e48bba9c7dab90837475a34d9".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyCallableShape (kw_py_guard_witness KwPyCallableShape) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyCallableShape) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyCallableShape
          (kw_py_guard_witness KwPyCallableShape))
        (generic_call_kw (kw_py_guard_witness KwPyCallableShape)).
  Proof. exact (call_kw_py_guard_necessary KwPyCallableShape). Qed.
End GuardMutation_ad39b0ea475ece2085bb.

Print Assumptions GuardMutation_ad39b0ea475ece2085bb.guard_necessary.
