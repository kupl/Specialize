From Stdlib Require Import Bool Arith Lia.

(** Observable recursion boundary shared by a generic Python-function call and
    a specialized direct frame entry.

    This model intentionally omits frame representation, reference counts,
    and the function body.  It retains exactly the distinction exposed by
    CPython's source at an exhausted Python recursion budget: generic
    [start_frame] raises [RecursionError], whereas an unchecked specialized
    [_PUSH_FRAME] enters the function body. *)
Module CPythonSubscriptGetitemRecursion.
  Record State : Type := {
    source_guard : bool;
    recursion_remaining : nat;
  }.

  Inductive Observation : Type :=
  | ReturnedFromGetitem
  | RaisedRecursionError.

  Definition generic_selected (s : State) : Observation :=
    if Nat.eqb (recursion_remaining s) 0
    then RaisedRecursionError
    else ReturnedFromGetitem.

  Definition specialized_unchecked (_s : State) : Observation :=
    ReturnedFromGetitem.

  Definition specialized_guarded (s : State) : Observation :=
    if source_guard s && Nat.ltb 1 (recursion_remaining s)
    then ReturnedFromGetitem
    else generic_selected s.

  Definition contextual_refinement
      (implementation specification : Observation) : Prop :=
    implementation = specification.

  Definition recursion_counterexample : State :=
    {| source_guard := true; recursion_remaining := 0 |}.

  Theorem extracted_source_guard_accepts_counterexample :
    source_guard recursion_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem unchecked_entry_differs_at_exhaustion :
    ~ contextual_refinement
        (specialized_unchecked recursion_counterexample)
        (generic_selected recursion_counterexample).
  Proof. intros H; discriminate H. Qed.

  Theorem missing_recursion_guard_refutes_refinement :
    source_guard recursion_counterexample = true /\
    ~ contextual_refinement
        (specialized_unchecked recursion_counterexample)
        (generic_selected recursion_counterexample).
  Proof.
    split.
    - exact extracted_source_guard_accepts_counterexample.
    - exact unchecked_entry_differs_at_exhaustion.
  Qed.

  Theorem guarded_entry_matches_generic :
    forall s,
      source_guard s && Nat.ltb 1 (recursion_remaining s) = true ->
      contextual_refinement
        (specialized_guarded s)
        (generic_selected s).
  Proof.
    intros s Hguard.
    unfold contextual_refinement, specialized_guarded.
    rewrite Hguard. unfold generic_selected.
    apply andb_true_iff in Hguard as [_ Hremaining].
    apply Nat.ltb_lt in Hremaining.
    destruct (recursion_remaining s) as [|remaining].
    - lia.
    - reflexivity.
  Qed.
End CPythonSubscriptGetitemRecursion.

Print Assumptions
  CPythonSubscriptGetitemRecursion.missing_recursion_guard_refutes_refinement.
Print Assumptions
  CPythonSubscriptGetitemRecursion.guarded_entry_matches_generic.
