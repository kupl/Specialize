From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_cac88e22fa5cf098f080.
  Import CPythonContainsOp.

  Definition mutation_identity : string := "cac88e22fa5cf098f0808b44b7caa779b2a7b33b22ecbd5714bbffd7a0cdc06f".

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
End GuardMutation_cac88e22fa5cf098f080.

Print Assumptions GuardMutation_cac88e22fa5cf098f080.guard_necessary.
