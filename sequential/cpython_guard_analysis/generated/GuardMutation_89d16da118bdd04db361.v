From Stdlib Require Import String Bool.

Open Scope string_scope.

Module GuardMutation_89d16da118bdd04db361.
  Definition mutation_identity : string := "89d16da118bdd04db3617059ded98af64d8a2647108b905af2d6ba4a280be4df".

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
End GuardMutation_89d16da118bdd04db361.

Print Assumptions GuardMutation_89d16da118bdd04db361.guard_equivalent.
