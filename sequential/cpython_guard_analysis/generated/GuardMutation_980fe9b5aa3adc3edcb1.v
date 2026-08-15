From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_980fe9b5aa3adc3edcb1.
  Import CPythonCallKw.

  Definition mutation_identity : string := "980fe9b5aa3adc3edcb1ffe08395c20339eb640099aace8dfccbcfc03a5c0d07".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_980fe9b5aa3adc3edcb1.

Print Assumptions GuardMutation_980fe9b5aa3adc3edcb1.guard_necessary.
