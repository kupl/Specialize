From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_b7a4dbe2009635213514.
  Import CPythonCallKw.

  Definition mutation_identity : string := "b7a4dbe2009635213514fd62ddc61f59bfc3bd368681531db8fd96360cdaf27e".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_b7a4dbe2009635213514.

Print Assumptions GuardMutation_b7a4dbe2009635213514.safe_relaxation.
