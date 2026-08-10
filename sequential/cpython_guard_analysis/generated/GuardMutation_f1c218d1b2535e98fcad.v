From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f1c218d1b2535e98fcad.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "f1c218d1b2535e98fcadd7e2fe5e441bca3f54911bd00cd4f5e8cc1c0b82b8b8".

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
End GuardMutation_f1c218d1b2535e98fcad.

Print Assumptions GuardMutation_f1c218d1b2535e98fcad.guard_necessary.
