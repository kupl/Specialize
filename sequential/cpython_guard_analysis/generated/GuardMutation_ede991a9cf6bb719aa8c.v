From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ede991a9cf6bb719aa8c.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "ede991a9cf6bb719aa8cca261f2665aa75e3318e34cf4b7fe35fa75e7bb93c45".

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
End GuardMutation_ede991a9cf6bb719aa8c.

Print Assumptions GuardMutation_ede991a9cf6bb719aa8c.guard_necessary.
