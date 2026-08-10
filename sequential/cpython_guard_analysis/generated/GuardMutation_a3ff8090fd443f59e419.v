From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_a3ff8090fd443f59e419.
  Import CPythonCallKw.

  Definition mutation_identity : string := "a3ff8090fd443f59e41939bb887c0a597fac53cca0d8dd6a2faffaf4b8abbd25".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_a3ff8090fd443f59e419.

Print Assumptions GuardMutation_a3ff8090fd443f59e419.guard_necessary.
