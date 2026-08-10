From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_d86144f14e595a8d3d98.
  Import CPythonCallKw.

  Definition mutation_identity : string := "d86144f14e595a8d3d9831b303102c08b730d1ca311df1c7fa41b1ffb683b116".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_d86144f14e595a8d3d98.

Print Assumptions GuardMutation_d86144f14e595a8d3d98.safe_relaxation.
