From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_382a7768dc2917ce00f8.
  Definition mutation_identity : string := "382a7768dc2917ce00f8f763381a3fb133233e5c348ef07ad7bbe68be4461f5b".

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
End GuardMutation_382a7768dc2917ce00f8.

Print Assumptions GuardMutation_382a7768dc2917ce00f8.guard_equivalent.
