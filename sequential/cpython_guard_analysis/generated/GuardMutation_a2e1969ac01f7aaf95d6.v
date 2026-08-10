From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a2e1969ac01f7aaf95d6.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "a2e1969ac01f7aaf95d62f72deb52f4e38bc79d99cd6719cd1b07c3793be009b".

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
End GuardMutation_a2e1969ac01f7aaf95d6.

Print Assumptions GuardMutation_a2e1969ac01f7aaf95d6.guard_necessary.
