From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_627e36071a214c2d8696.
  Import CPythonToBool.

  Definition mutation_identity : string := "627e36071a214c2d8696472c47634cbee95583c7a8f5ab84074538f87c31ec2d".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_exact_int_ignoring_compactness item
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => finish s rest (trusted_truth_fast item)
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem relaxed_guard_refinement :
    forall s,
      mutated_guard s = true ->
      contextual_refinement
        (mutated_specialized s)
        (generic_to_bool s).
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|item rest]; [discriminate|].
    destruct item; simpl in Hguard; try discriminate; reflexivity.
  Qed.
End GuardMutation_627e36071a214c2d8696.

Print Assumptions GuardMutation_627e36071a214c2d8696.relaxed_guard_refinement.
