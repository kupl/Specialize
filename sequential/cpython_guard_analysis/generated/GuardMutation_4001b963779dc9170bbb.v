From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_4001b963779dc9170bbb.
  Import CPythonCallKw.

  Definition mutation_identity : string := "4001b963779dc9170bbb4432f25fae336f47c31eff24516cd6ce24fdb277fd35".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_4001b963779dc9170bbb.

Print Assumptions GuardMutation_4001b963779dc9170bbb.guard_necessary.
