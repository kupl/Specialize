From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_67f37a7b1a569cee5985.
  Import CPythonCallKw.

  Definition mutation_identity : string := "67f37a7b1a569cee5985da1a7d461639e35598d3117182ad40f6a195de8db5de".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_67f37a7b1a569cee5985.

Print Assumptions GuardMutation_67f37a7b1a569cee5985.guard_necessary.
