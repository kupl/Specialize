From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_48c7a86ba636d68d78a4.
  Definition mutation_identity : string := "48c7a86ba636d68d78a41f56a7aa59eea7e937fde8c8480e8ca58ff74fc23b22".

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
End GuardMutation_48c7a86ba636d68d78a4.

Print Assumptions GuardMutation_48c7a86ba636d68d78a4.guard_equivalent.
