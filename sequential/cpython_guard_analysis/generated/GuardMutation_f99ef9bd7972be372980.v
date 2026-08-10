From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_f99ef9bd7972be372980.
  Import CPythonCallEx.

  Definition mutation_identity : string := "f99ef9bd7972be37298024e0cc5522fe8ca4629a91730b41976250faf65086c5".

  Theorem safe_relaxation :
    forall input : ExState,
      ex_external_call_contract input ->
      guard_call_ex_non_py_without_python_exclusion input = true ->
      contextual_refinement
        (specialized_call_ex_non_py_without_python_exclusion input)
        (generic_call_ex input).
  Proof.
    intros input. exact
      (call_ex_non_py_without_python_exclusion_refinement input).
  Qed.
End GuardMutation_f99ef9bd7972be372980.

Print Assumptions GuardMutation_f99ef9bd7972be372980.safe_relaxation.
