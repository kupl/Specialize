From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_480132542f694b64579c.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "480132542f694b64579cfd0513a18a674fdb9f686e330428495af3d38de94fd2".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludePyFunction input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludePyFunction input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludePyFunction). Qed.
End GuardMutation_480132542f694b64579c.

Print Assumptions GuardMutation_480132542f694b64579c.safe_relaxation.
