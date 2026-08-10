From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_32cafbb53a07647986fd.
  Import CPythonCallKw.

  Definition mutation_identity : string := "32cafbb53a07647986fd0d57a6b71ed4a4ac4f4256287d7550cf385c82effd87".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_32cafbb53a07647986fd.

Print Assumptions GuardMutation_32cafbb53a07647986fd.guard_necessary.
