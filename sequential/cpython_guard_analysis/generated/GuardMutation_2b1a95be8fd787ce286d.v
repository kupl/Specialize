From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_2b1a95be8fd787ce286d.
  Definition mutation_identity : string := "2b1a95be8fd787ce286df4c6407b8f1894c5ef851d31d977b02259598e7a0f17".

  Inductive CandidateRuntimeType : Type :=
  | ExactAsyncGenASend
  | ProperAsyncGenASendSubtype.

  Definition source_admissible (candidate : CandidateRuntimeType) : Prop :=
    match candidate with
    | ExactAsyncGenASend => True
    | ProperAsyncGenASendSubtype => False
    end.

  Definition original_type_guard
      (candidate : CandidateRuntimeType) : bool :=
    match candidate with
    | ExactAsyncGenASend => true
    | ProperAsyncGenASendSubtype => false
    end.

  Definition relaxed_type_guard (_ : CandidateRuntimeType) : bool := true.

  Theorem guard_equivalent : forall candidate,
    source_admissible candidate ->
    original_type_guard candidate = relaxed_type_guard candidate.
  Proof. intros [] Hadmissible; try reflexivity; contradiction. Qed.
End GuardMutation_2b1a95be8fd787ce286d.

Print Assumptions GuardMutation_2b1a95be8fd787ce286d.guard_equivalent.
