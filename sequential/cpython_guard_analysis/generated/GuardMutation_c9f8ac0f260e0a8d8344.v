From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_c9f8ac0f260e0a8d8344.
  Import CPythonCallKw.

  Definition mutation_identity : string := "c9f8ac0f260e0a8d83446894f35b203ea486414a50cb29b8ea410e9ec5546955".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_c9f8ac0f260e0a8d8344.

Print Assumptions GuardMutation_c9f8ac0f260e0a8d8344.guard_necessary.
