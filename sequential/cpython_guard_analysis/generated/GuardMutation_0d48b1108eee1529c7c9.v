From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0d48b1108eee1529c7c9.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "0d48b1108eee1529c7c9d9ee47edd32e026f214d705bd77700f28e4826260740".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | (VExactSet _ | VExactFrozenSet _ | VSetSubclass _ _) :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_fast_step (s : State) : Outcome :=
    match stack s with
    | VSetSubclass raw_result _ :: _item :: rest =>
        apply_result s rest raw_result
    | _ => fast_step ContainsSet s
    end.

  Definition witness : State :=
    {| stack :=
          [VSetSubclass (Member true) (Member false); VKey 7];
       ip := 4%nat;
       exc := None;
       invert_membership := false |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_contains ContainsSet witness = false /\
    ~ contextual_refinement
        (mutated_fast_step witness)
        (generic_contains witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_0d48b1108eee1529c7c9.

Print Assumptions GuardMutation_0d48b1108eee1529c7c9.guard_necessary.
