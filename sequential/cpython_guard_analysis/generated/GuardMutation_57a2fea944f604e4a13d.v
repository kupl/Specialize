From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_57a2fea944f604e4a13d.
  Import CPythonCallKw.

  Definition mutation_identity : string := "57a2fea944f604e4a13dfd3300a57df0bbd23b899f99d1f1f8c4e3f1851ea4cb".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_57a2fea944f604e4a13d.

Print Assumptions GuardMutation_57a2fea944f604e4a13d.guard_necessary.
