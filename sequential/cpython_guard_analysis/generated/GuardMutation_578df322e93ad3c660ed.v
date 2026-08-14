From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_578df322e93ad3c660ed.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "578df322e93ad3c660ed147cb9ab740234a3fa7e7074fce9d104c2c9310c5504".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | (VExactDict _ | VExactFrozenDict _ | VDictSubclass _ _) :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_fast_step (s : State) : Outcome :=
    match stack s with
    | VDictSubclass raw_result _ :: _item :: rest =>
        apply_result s rest raw_result
    | _ => fast_step ContainsDict s
    end.

  Definition witness : State :=
    {| stack :=
          [VDictSubclass (Member true) (Member false); VKey 7];
       ip := 4%nat;
       exc := None;
       invert_membership := false |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_contains ContainsDict witness = false /\
    ~ contextual_refinement
        (mutated_fast_step witness)
        (generic_contains witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_578df322e93ad3c660ed.

Print Assumptions GuardMutation_578df322e93ad3c660ed.guard_necessary.
